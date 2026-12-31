"""LoopMaster trust and classification policy over the public Engram store."""
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
from importlib.resources import files
import json
import os
from pathlib import Path
import re
import sqlite3
from types import SimpleNamespace
from uuid import uuid4

from .._vendor.engram import bio_ext, concept_ext, engram as engine

TENANT = 'local'
CLASSES = {'loop': 'Loop', 'plan_once': 'PlanOnce', 'never_loop': 'NeverLoop'}
SAFE = {'loop', 'plan_once'}
CONCEPTS = (*CLASSES.values(), 'MaxIterations', 'Budget', 'NoProgress', 'GoalSignal',
            'RepeatedError', 'HumanGate', 'ScopeEscape', 'ReAct', 'Reflexion', 'SelfRefine',
            'PlanAndExecute', 'EvaluatorOptimizer', 'RalphLoop', 'Reversible',
            'ExternalSideEffect', 'Irreversible')
VERDICTS = {'confirm', 'contradict', 'refine', 'retire', 'reactivate'}
MIN_CORRECTIONS = 2
EXTRA_SCHEMA = '''
CREATE TABLE IF NOT EXISTS loop_feedback_review (
    feedback_id TEXT PRIMARY KEY REFERENCES feedback(feedback_id),
    recommendation_id TEXT NOT NULL REFERENCES events(event_id),
    review_state TEXT NOT NULL,
    reviewed_at TEXT,
    reason TEXT
);
CREATE TABLE IF NOT EXISTS loop_evaluation_version (
    evaluation_id TEXT PRIMARY KEY REFERENCES evaluations(evaluation_id),
    fingerprint TEXT NOT NULL,
    replacement TEXT NOT NULL,
    feedback_ids TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS loop_one_rule_per_task_type
ON engrams(trigger_context) WHERE kind = 'classification_rule';
CREATE TRIGGER IF NOT EXISTS loop_events_no_replace BEFORE INSERT ON events
WHEN EXISTS (SELECT 1 FROM events WHERE event_id=NEW.event_id)
BEGIN SELECT RAISE(ABORT, 'events are append-only'); END;
CREATE TRIGGER IF NOT EXISTS loop_labels_no_replace BEFORE INSERT ON event_labels
WHEN EXISTS (SELECT 1 FROM event_labels WHERE label_id=NEW.label_id)
BEGIN SELECT RAISE(ABORT, 'event_labels are append-only'); END;
CREATE TRIGGER IF NOT EXISTS loop_bindings_no_replace BEFORE INSERT ON engram_concepts
WHEN EXISTS (SELECT 1 FROM engram_concepts WHERE binding_id=NEW.binding_id)
BEGIN SELECT RAISE(ABORT, 'engram_concepts are append-only'); END;
'''


def _id(prefix):
    return f'{prefix}-{uuid4().hex}'


def _json(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, allow_nan=False)


def _now():
    return datetime.now(timezone.utc).isoformat()


_REDACTIONS = (
    re.compile(r'-----BEGIN [^-\n]*PRIVATE KEY-----[\s\S]*?-----END [^-\n]*PRIVATE KEY-----', re.I),
    re.compile(r'\bBearer\s+[A-Za-z0-9._~+/=-]+', re.I),
    re.compile(r'\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b'),
    re.compile(r'\b(?:AIza[\w-]{20,}|sk_(?:live|test)_[\w-]+|hf_[A-Za-z0-9]{20,}|ASIA[A-Z0-9]{16})\b'),
    re.compile(r'(?i)\b(?:api[ _-]?key|access[ _-]?key|auth(?:orization)?|token|password|secret|passwd|credential|private[ _-]?key)[\"\']?\s*[:=]\s*(?:\"[^\"\n]*\"|\'[^\'\n]*\'|[^\s,;]+)'),
    re.compile(r'(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b'),
    re.compile(r'(?<![:/])(?:[A-Za-z]:\\Users\\|/(?:Users|home|workspace)/)[^\s\"\';,]+'),
)
_SENSITIVE_KEY = re.compile(r'(?i)(?:^|[_ -])(?:pass(?:word|wd)?|secret|token|authorization|credential|(?:api|private|access)[_ -]?key|email)(?:$|[_ -])')


def _scrub(value):
    if isinstance(value, str):
        value = engine.scrub(value)
        for rule in _REDACTIONS:
            value = rule.sub('[REDACTED]', value)
        return value
    if isinstance(value, dict):
        return {_scrub(key): '[REDACTED]' if _SENSITIVE_KEY.search(key) else _scrub(val)
                for key, val in value.items()}
    if isinstance(value, (list, tuple)):
        return [_scrub(item) for item in value]
    return value


def _concept_id(value):
    return CLASSES.get(value, value)


class EngramBackend:
    name = 'engram'

    @staticmethod
    def _store_path(scope, home):
        if not isinstance(scope, str) or not scope:
            raise ValueError('Memory scope must be a non-empty string')
        if home is None:
            from .registry import data_home
            home = data_home()
        return Path(home) / 'memory' / (sha256(scope.encode('utf-8')).hexdigest() + '.sqlite3')

    @classmethod
    def preview(cls, scope='default', *, home=None, at=None):
        """Run maintenance on an in-memory snapshot without initializing a disk store."""
        copy = cls.__new__(cls)
        copy.scope, copy.path = _scrub(scope), cls._store_path(scope, home)
        copy._con = engine.connect(':memory:')
        try:
            if copy.path.exists():
                source = sqlite3.connect(copy.path.resolve().as_uri() + '?mode=ro', uri=True)
                try:
                    source.backup(copy._con)
                finally:
                    source.close()
            copy._initialize()
            return copy.consolidate(dry_run=True, at=at)
        finally:
            copy.close()

    def __init__(self, scope='default', *, home=None):
        self.path = self._store_path(scope, home)
        self.scope = _scrub(scope)
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd = os.open(self.path, os.O_CREAT | os.O_RDWR, 0o600)
        os.close(fd)
        self._con = engine.connect(self.path)
        self._initialize()

    def _initialize(self):
        try:
            self._con.executescript(files(engine.__package__).joinpath('schema.sql').read_text(encoding='utf-8'))
            self._con.executescript(EXTRA_SCHEMA)
            with self._tx() as con:
                engine.migrate_columns(con)
                if con.execute('SELECT 1 FROM tenants WHERE tenant_id=?', (TENANT,)).fetchone() is None:
                    ts = _now()
                    con.execute('INSERT INTO tenants VALUES (?,?,?,?)', (TENANT, 'LoopMaster', 'owner', ts))
                    con.execute('INSERT INTO ontology_versions VALUES (?,?,?,?)', ('v1', ts, 'LoopMaster scheme', 'current'))
                    con.executemany('INSERT INTO ontology_nodes(node_id,tenant_id,class,label,ontology_version) '
                                    'VALUES (?,?,?,?,?)', ((c, TENANT, 'Class', c, 'v1') for c in CONCEPTS))
                self._seed(con)
        except BaseException:
            self.close()
            raise

    @contextmanager
    def _tx(self, *, dry_run=False, write=True):
        con = self._con
        con.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
        try:
            yield con
            if dry_run:
                con.rollback()
            else:
                con.commit()
        except BaseException:
            con.rollback()
            raise

    @staticmethod
    def _follow(con, concept, version):
        if concept == 'unclassified':
            return concept
        row = con.execute('SELECT ontology_version FROM ontology_nodes WHERE node_id=?', (concept,)).fetchone()
        if row is None:
            return 'unclassified'
        if row[0] == version:
            return concept
        targets, _, _, _, deprecated = concept_ext.trace(con, concept, row[0], version)
        targets = sorted(set(targets))
        return targets[0] if len(targets) == 1 and not deprecated else 'unclassified'

    def _event(self, con, kind, data, concept='unclassified'):
        data = _scrub(data)
        event_id, ts = _id('event'), _now()
        version = concept_ext.current_version(con)
        if concept == 'unclassified' and kind == 'advice' and not data.get('advice', {}).get('needs_review'):
            concept = CLASSES.get(data.get('classification'), concept)
        label = self._follow(con, _concept_id(concept), version)
        con.execute('INSERT INTO events(event_id,tenant_id,activity,ts,captured_at,summary,source_ref) VALUES (?,?,?,?,?,?,?)',
                    (event_id, TENANT, _scrub(kind), ts, ts, _json(data), data.get('source') if isinstance(data.get('source'), str) else None))
        con.execute('INSERT INTO event_labels(event_id,tenant_id,concept_id,ontology_version,confidence,ts) VALUES (?,?,?,?,?,?)',
                    (event_id, TENANT, label, version, float(label != 'unclassified'), ts))
        bio_ext.capture_event(con, event_id, lambda: ts, version)
        return event_id

    def _seed(self, con):
        """Record bundled reference knowledge as candidates, never as user rules."""
        if con.execute("SELECT 1 FROM engrams WHERE kind='public_reference' LIMIT 1").fetchone():
            return
        knowledge = files('loopmaster').joinpath('knowledge')
        sources = json.loads(knowledge.joinpath('sources.json').read_text(encoding='utf-8'))
        defaults = json.loads(knowledge.joinpath('framework_defaults.json').read_text(encoding='utf-8'))
        rows = [(key, row, row['finding']) for key, row in sources.items()]
        rows.extend((f"{row['framework']} {row['version']}", row, row['behavior']) for row in defaults)
        ts, version = _now(), concept_ext.current_version(con)
        for key, item, finding in rows:
            raw = self._event(con, 'public_reference', {'key': key, **item})
            eid = _id('engram')
            con.execute('INSERT INTO engrams(engram_id,tenant_id,scope,kind,trigger_context,rule_content,strength,'
                        'created_at,last_reactivated,ontology_version) VALUES (?,?,?,?,?,?,?,?,?,?)',
                        (eid, TENANT, self.scope, 'public_reference', key, finding, 0.5, ts, ts, version))
            self._evidence(con, eid, raw, 'derived_from')

    def record_event(self, kind, data, *, concept='unclassified'):
        if kind == 'outcome':
            recommendation_id = data.get('recommendation_id') or data.get('id')
            if concept == 'unclassified' and isinstance(recommendation_id, str):
                recommendation = self.get_event(recommendation_id)
                if recommendation and recommendation['kind'] == 'advice':
                    concept = recommendation['concept']
        with self._tx() as con:
            return self._event(con, kind, data, concept)

    def get_event(self, id):
        row = self._con.execute('SELECT e.*, l.concept_id, l.ontology_version FROM events e '
                                'LEFT JOIN current_event_labels l ON l.event_id=e.event_id AND l.facet=\'activity\' '
                                'WHERE e.event_id=? AND e.tenant_id=?', (id, TENANT)).fetchone()
        if row is None:
            return None
        return {'id': id, 'event_id': id, 'kind': row['activity'], 'data': json.loads(row['summary']),
                'concept': row['concept_id'], 'scheme_version': row['ontology_version'], 'ts': row['ts']}

    def _rule(self, con, task_type):
        return con.execute('SELECT * FROM engrams WHERE kind=\'classification_rule\' AND trigger_context=? AND tenant_id=?',
                           (_scrub(task_type), TENANT)).fetchone()

    @staticmethod
    def _bind(con, rule, classification, ts):
        prev = concept_ext.current_bindings(con, rule['engram_id'])
        version = concept_ext.current_version(con)
        concept = EngramBackend._follow(con, CLASSES[classification], version)
        if prev and prev[0]['concept_id'] == concept and prev[0]['ontology_version'] == version:
            return
        con.execute('INSERT INTO engram_concepts(engram_id,tenant_id,concept_id,ontology_version,relation,source,supersedes,ts) '
                    'VALUES (?,?,?,?,?,?,?,?)', (rule['engram_id'], TENANT, concept, version, 'about',
                    'capture', prev[0]['binding_id'] if prev else None, ts))

    @staticmethod
    def _snapshot(con, rule, ts, reason):
        con.execute('INSERT INTO engram_versions(engram_id,ts,rule_content,strength,status,reason) VALUES (?,?,?,?,?,?)',
                    (rule['engram_id'], ts, rule['rule_content'], rule['strength'], rule['status'], reason))

    def retrieve(self, task_type):
        with self._tx() as con:
            row = self._rule(con, task_type)
            if (not row or row['status'] != 'active' or row['rule_content'] not in SAFE
                    or not row['promoted_by'] or row['priority'] == 'critical'):
                return None
            ts = _now()
            eid = row['engram_id']
            if not con.execute('SELECT 1 FROM evaluations JOIN loop_evaluation_version USING(evaluation_id) '
                               'WHERE evaluation_id=? AND engram_id=? AND tenant_id=? AND passed=1 AND replacement=?',
                               (row['promoted_by'], eid, TENANT, row['rule_content'])).fetchone():
                return None
            window = engine.window_end(ts)
            con.execute('INSERT INTO engram_uses(engram_id,tenant_id,ts,kind,ref) VALUES (?,?,?,?,?)',
                        (eid, TENANT, ts, 'retrieved', _scrub(task_type)))
            con.execute('UPDATE engrams SET labile_until=? WHERE engram_id=?', (window, eid))
            self._migrate(con, 'engram', eid, 'retrieval', ts, window)
            return {'classification': row['rule_content'], 'evidence_id': eid}

    def feedback(self, recommendation_id, verdict, note, replacement, *, trusted=False):
        if verdict not in VERDICTS:
            raise ValueError('Unknown feedback verdict')
        with self._tx() as con:
            rec = self.get_event(recommendation_id)
            if rec is None or rec['kind'] != 'advice':
                return {'saved': False, 'applied': False, 'message': 'Unknown recommendation in this scope.'}
            payload = rec['data']
            fid, ts = _id('feedback'), _now()
            note, replacement = _scrub(note), _scrub(replacement)
            event_id = self._event(con, 'correction', {'recommendation_id': recommendation_id, 'verdict': verdict,
                                                       'note': note, 'replacement': replacement,
                                                       'trust': 'operator' if trusted is True else 'untrusted'},
                                   rec['concept'])
            con.execute('INSERT INTO feedback(feedback_id,tenant_id,source,verdict,note,replacement_rule,ts,event_id) '
                        'VALUES (?,?,?,?,?,?,?,?)', (fid, TENANT, 'user' if trusted is True else 'mcp_agent',
                                                      verdict, note, replacement, ts, event_id))
            guarded = bool(payload.get('critical')) or payload.get('classification') == 'never_loop'
            state = 'blocked' if guarded else 'pending'
            reason = 'Critical approval gates cannot be changed.' if guarded else None
            con.execute('INSERT INTO loop_feedback_review VALUES (?,?,?,?,?)', (fid, recommendation_id, state, None, reason))
            if trusted is True and not guarded:
                return self._accept_feedback(con, fid, rec, ts, approved=False)
            return {'id': fid, 'feedback_id': fid, 'saved': True, 'applied': False, 'status': state,
                    'message': reason or 'Untrusted feedback queued for local human review.'}

    def _accept_feedback(self, con, fid, rec, ts, *, approved):
        fb = dict(con.execute('SELECT * FROM feedback WHERE feedback_id=?', (fid,)).fetchone())
        data, verdict = rec['data'], fb['verdict']
        eid = None
        state, applied, reason = 'approved', False, None
        task_type = data.get('task_type')
        classification = data.get('classification')
        replacement = fb['replacement_rule']
        learning = verdict in ('refine', 'contradict') and replacement in SAFE
        row = self._rule(con, task_type) if isinstance(task_type, str) and task_type else None
        if row is not None and row['priority'] == 'critical':
            state, reason = 'blocked', 'Critical approval gates cannot be changed.'
        elif learning and classification in SAFE and isinstance(task_type, str) and task_type:
            if row is None:
                eid = _id('engram')
                version = concept_ext.current_version(con)
                con.execute('INSERT INTO engrams(engram_id,tenant_id,scope,kind,trigger_context,rule_content,strength,'
                            'created_at,last_reactivated,ontology_version) VALUES (?,?,?,?,?,?,?,?,?,?)',
                            (eid, TENANT, self.scope, 'classification_rule', task_type, classification, 0.5, ts, ts, version))
                row = self._rule(con, task_type)
                self._bind(con, row, classification, ts)
                self._snapshot(con, row, ts, 'created')
            eid = row['engram_id']
            self._evidence(con, eid, rec['id'], 'derived_from')
            reason = 'Approved observation; requires repeated corrections and evaluation.'
        elif verdict in ('confirm', 'retire', 'reactivate', 'contradict') and replacement is None and row:
            eid = row['engram_id']
            fb.update(engram_id=eid, source='user', ts=ts)
            reason = engine.apply_feedback(con, fb)
            applied = True
            if verdict == 'retire':
                # Discard earlier outstanding votes; a new gate is required after retirement.
                self._clear_votes(con, eid, 'Superseded by retirement.')
            self._evidence(con, eid, fb['event_id'], 'contradicts' if verdict == 'contradict' else 'supports')
        else:
            reason = 'Saved for reference; no supported classification change or learned rule.'
            state = 'not_applicable'
        con.execute('UPDATE feedback SET engram_id=?, source=?, applied=? WHERE feedback_id=?',
                    (eid, 'reviewed' if approved else 'user', int(applied), fid))
        con.execute('UPDATE loop_feedback_review SET review_state=?,reviewed_at=?,reason=? WHERE feedback_id=?',
                    (state, ts, reason, fid))
        return {'id': fid, 'feedback_id': fid, 'engram_id': eid, 'saved': True, 'applied': applied,
                'status': state, 'message': reason}

    @staticmethod
    def _evidence(con, eid, event, relation):
        con.execute('INSERT OR IGNORE INTO engram_evidence VALUES (?,?,?)', (eid, event, relation))

    @staticmethod
    def _clear_votes(con, eid, reason):
        con.execute('UPDATE loop_feedback_review SET review_state=\'superseded\',reason=? '
                    'WHERE review_state=\'approved\' AND feedback_id IN (SELECT feedback_id FROM feedback '
                    'WHERE engram_id=? AND applied=0)', (reason, eid))

    @staticmethod
    def _votes(con, eid):
        rows = con.execute('SELECT f.feedback_id,f.replacement_rule,f.event_id,r.recommendation_id,r.reviewed_at '
                           'FROM feedback f JOIN loop_feedback_review r USING(feedback_id) '
                           'WHERE f.engram_id=? AND f.applied=0 AND r.review_state=\'approved\' '
                           'AND f.source IN (\'user\',\'reviewed\') AND f.replacement_rule IN (\'loop\',\'plan_once\') '
                           'AND f.verdict IN (\'refine\',\'contradict\') ORDER BY r.reviewed_at, f.feedback_id', (eid,))
        # A recommendation contributes at most one current observation.
        observations = {r['recommendation_id']: r for r in rows}
        return list(observations.values())

    @staticmethod
    def _fingerprint(row, votes):
        return _json([row['rule_content'], row['status'], row['promoted_by'], sorted(v['feedback_id'] for v in votes)])

    def _evaluate(self, con, eid, ts):
        row = con.execute('SELECT * FROM engrams WHERE engram_id=? AND tenant_id=?', (eid, TENANT)).fetchone()
        if row is None:
            return {'passed': False, 'message': 'Unknown engram in this scope.'}
        votes = self._votes(con, eid)
        choices = {v['replacement_rule'] for v in votes}
        replacement = next(iter(choices)) if len(choices) == 1 else ''
        changed = row['status'] != 'active' or row['rule_content'] != replacement
        passed = (row['priority'] != 'critical' and replacement in SAFE and changed and len(votes) >= MIN_CORRECTIONS)
        evaluation_id = _id('eval')
        con.execute('INSERT INTO evaluations(evaluation_id,tenant_id,engram_id,metric,treatment_value,passed,ts,note) '
                    'VALUES (?,?,?,?,?,?,?,?)', (evaluation_id, TENANT, eid, 'independent_approved_corrections',
                    len(votes), int(passed), ts, 'Only consistent, non-critical classifications may be promoted.'))
        con.execute('INSERT INTO loop_evaluation_version VALUES (?,?,?,?)', (evaluation_id, self._fingerprint(row, votes),
                    replacement, _json([v['feedback_id'] for v in votes])))
        return {'evaluation_id': evaluation_id, 'engram_id': eid, 'passed': passed, 'corrections': len(votes)}

    def evaluate(self, engram_id):
        with self._tx() as con:
            return self._evaluate(con, engram_id, _now())

    def _promote(self, con, eid, evaluation_id, ts):
        row = con.execute('SELECT * FROM engrams WHERE engram_id=? AND tenant_id=?', (eid, TENANT)).fetchone()
        gate = con.execute('SELECT * FROM evaluations JOIN loop_evaluation_version USING(evaluation_id) '
                           'WHERE evaluation_id=? AND engram_id=? AND tenant_id=? AND passed=1',
                           (evaluation_id, eid, TENANT)).fetchone()
        votes = self._votes(con, eid)
        if (row is None or gate is None or row['priority'] == 'critical' or gate['replacement'] not in SAFE
                or gate['fingerprint'] != self._fingerprint(row, votes)):
            return {'promoted': False, 'message': 'Promotion requires a passed evaluation of the current observations.'}
        replacement = gate['replacement']
        self._snapshot(con, row, ts, 'before evaluation-gated reconsolidation')
        version = concept_ext.current_version(con)
        con.execute('UPDATE engrams SET status=\'active\',rule_content=?,promoted_by=?,strength=?,last_reactivated=?,'
                    'last_consolidated=?,ontology_version=?,reconsolidation_count=reconsolidation_count+1 WHERE engram_id=?',
                    (replacement, evaluation_id, max(0.65, row['strength']), ts, ts, version, eid))
        self._bind(con, row, replacement, ts)
        for vote in votes:
            self._evidence(con, eid, vote['event_id'], 'supports')
            con.execute('UPDATE feedback SET applied=1 WHERE feedback_id=?', (vote['feedback_id'],))
        self._clear_votes(con, eid, 'Superseded by a newer observation or promotion.')
        engine.log(con, TENANT, eid, 'promote', evaluation_id)
        return {'promoted': True, 'engram_id': eid, 'evaluation_id': evaluation_id, 'classification': replacement}

    def promote(self, engram_id, evaluation_id):
        with self._tx() as con:
            return self._promote(con, engram_id, evaluation_id, _now())

    @staticmethod
    def _migrate(con, kind, target, trigger, ts, window=None):
        # Do not keep duplicating unresolved split entries on each retrieval or run.
        if con.execute('SELECT 1 FROM review_queue WHERE target_kind=? AND target_id=? AND status=\'open\'',
                       (kind, target)).fetchone():
            return []
        clock = lambda: ts
        if kind == 'engram':
            return concept_ext.migrate_engram(con, target, trigger, clock, window)
        return concept_ext.migrate_event_label(con, target, trigger, clock)

    def consolidate(self, dry_run=False, at=None):
        ref = datetime.fromisoformat(at.replace('Z', '+00:00')) if at else datetime.now(timezone.utc)
        if ref.tzinfo is None:
            ref = ref.replace(tzinfo=timezone.utc)
        ts = ref.isoformat()
        defaults = json.loads(files('loopmaster').joinpath('knowledge', 'framework_defaults.json').read_text(encoding='utf-8'))
        report = {'saved': not dry_run, 'dry_run': dry_run, 'at': ts, 'promoted': [], 'archived': [],
                  'decayed': 0, 'migrations': 0, 'drift': [], 'gate_check': [],
                  'defaults_to_recheck': [f"{row['framework']} {row['version']}" for row in defaults
                                          if (ref.date() - datetime.fromisoformat(row['checked_date']).date()).days > 180
                                          or not row['verified']]}
        with self._tx(dry_run=dry_run) as con:
            for row in con.execute("SELECT * FROM engrams WHERE tenant_id=? AND kind<>'public_reference'", (TENANT,)).fetchall():
                eid = row['engram_id']
                promoted = False
                if len(self._votes(con, eid)) >= MIN_CORRECTIONS:
                    gate = self._evaluate(con, eid, ts)
                    if gate['passed']:
                        promoted = self._promote(con, eid, gate['evaluation_id'], ts)['promoted']
                        if promoted:
                            report['promoted'].append(eid)
                if not promoted and row['status'] in ('candidate', 'active') and row['priority'] != 'critical':
                    clocks = [datetime.fromisoformat(s) for s in
                              (row['last_reactivated'] or row['created_at'], row['last_consolidated']) if s]
                    days = (ref - max(clocks)).total_seconds() / 86400
                    if days > 0:
                        strength = max(engine.DECAY_FLOOR, row['strength'] * 0.5 ** (days / (row['stability_days'] or 60)))
                        status = 'archived' if strength <= engine.DECAY_FLOOR else row['status']
                        if status == 'archived':
                            self._snapshot(con, row, ts, 'before archival')
                            report['archived'].append(eid)
                        con.execute('UPDATE engrams SET strength=?,status=?,last_consolidated=? WHERE engram_id=?',
                                    (strength, status, ts, eid))
                        report['decayed'] += 1
                if (ref - datetime.fromisoformat(row['last_reactivated'] or row['created_at'])).days >= 7:
                    report['migrations'] += len(self._migrate(con, 'engram', eid, 'cron', ts))
            for event_id, captured in con.execute('SELECT event_id,ts FROM events WHERE tenant_id=?', (TENANT,)):
                if (ref - datetime.fromisoformat(captured)).days >= 7:
                    report['migrations'] += len(self._migrate(con, 'event', event_id, 'cron', ts))
            bio_ext.recompute_activation(con, ref)
            for row in con.execute('SELECT * FROM engrams WHERE tenant_id=? AND status=\'active\'', (TENANT,)):
                eid = row['engram_id']
                gate = con.execute('SELECT passed,replacement,feedback_ids FROM evaluations '
                                   'JOIN loop_evaluation_version USING(evaluation_id) '
                                   'WHERE evaluation_id=? AND engram_id=?', (row['promoted_by'], eid)).fetchone()
                if not gate or not gate['passed'] or row['rule_content'] not in SAFE:
                    report['gate_check'].append(eid)
                if gate:
                    ids = json.loads(gate['feedback_ids'])
                    evidence = {r[0] for r in con.execute('SELECT event_id FROM engram_evidence WHERE engram_id=?', (eid,))}
                    supporting = 0
                    for fid in ids:
                        raw = con.execute('SELECT e.event_id,e.summary FROM events e JOIN feedback f '
                                          'ON f.event_id=e.event_id WHERE f.feedback_id=?', (fid,)).fetchone()
                        if raw and raw[0] in evidence and json.loads(raw[1]).get('replacement') == row['rule_content']:
                            supporting += 1
                    if gate['replacement'] != row['rule_content'] or supporting < MIN_CORRECTIONS:
                        report['drift'].append(eid)
            if not dry_run:
                con.execute('INSERT INTO consolidation_runs VALUES (?,?,?,?,?,?)',
                            (_id('run'), TENANT, ts, _now(), 0, _json(report)))
        return report

    def review_queue(self):
        con = self._con
        feedback = [dict(r) for r in con.execute('SELECT f.feedback_id AS id, \'feedback\' AS kind, '
                    'r.recommendation_id,f.verdict,f.note,f.replacement_rule AS replacement,f.ts '
                    'FROM feedback f JOIN loop_feedback_review r USING(feedback_id) WHERE r.review_state=\'pending\' ORDER BY f.ts')]
        proposals = [self._proposal_output(r) for r in con.execute('SELECT * FROM ontology_change_proposals '
                     'WHERE status=\'proposed\' ORDER BY created_at')]
        migrations = [dict(r, id=f"migration-{r['review_id']}") for r in con.execute('SELECT * FROM review_queue '
                      'WHERE status=\'open\' ORDER BY review_id')]
        return feedback + proposals + migrations

    @staticmethod
    def _proposal_output(row):
        return {'id': row['proposal_id'], 'proposal_id': row['proposal_id'], 'kind': row['kind'],
                'status': row['status'], 'source_concepts': json.loads(row['source_concepts']),
                'target_concepts': json.loads(row['target_concepts']), 'note': row['note'], 'saved': True}

    def propose(self, kind, concepts, note):
        # Split format: [source, child, child, ...]; merge format: [source, source, ..., target].
        if kind not in ('split', 'merge') or not isinstance(concepts, (list, tuple)) or len(concepts) < 3:
            raise ValueError('Provide [source, child, child, ...] for split or [source, source, ..., target] for merge.')
        if any(not isinstance(c, str) or not re.fullmatch(r'[\w-]{1,64}', c) or _scrub(c) != c for c in concepts):
            raise ValueError('Concept identifiers must be 1–64 letters, digits, underscores or hyphens.')
        concepts = [_concept_id(c) for c in concepts]
        if len(set(concepts)) != len(concepts) or 'unclassified' in concepts:
            raise ValueError('Concept identifiers must be distinct and cannot be unclassified.')
        sources, targets = (concepts[:1], concepts[1:]) if kind == 'split' else (concepts[:-1], concepts[-1:])
        if {'NeverLoop', 'HumanGate', 'Irreversible', 'ExternalSideEffect'}.intersection(sources):
            raise ValueError('Critical gate and risk concepts cannot be changed.')
        with self._tx() as con:
            self._check_proposal(con, sources, targets)
            pid = _id('proposal')
            con.execute('INSERT INTO ontology_change_proposals(proposal_id,tenant_id,kind,source_concepts,target_concepts,'
                        'status,created_at,note) VALUES (?,?,?,?,?,?,?,?)', (pid, TENANT, kind, _json(sources),
                        _json([{'id': c, 'label': c, 'keywords': []} for c in targets]), 'proposed', _now(), _scrub(note)))
            return self._proposal_output(con.execute('SELECT * FROM ontology_change_proposals WHERE proposal_id=?', (pid,)).fetchone())

    @staticmethod
    def _check_proposal(con, sources, targets):
        nodes = {r[0]: r[1] for r in con.execute('SELECT node_id,deprecated_in FROM ontology_nodes')}
        if any(c not in nodes or nodes[c] for c in sources):
            raise ValueError('Every source concept must be defined and current in this scope.')
        if any(c in nodes for c in targets):
            raise ValueError('Target concept identifiers must be new in this scope.')

    def review(self, id, decision):
        if decision not in ('approve', 'reject'):
            raise ValueError('Review decision must be approve or reject.')
        with self._tx() as con:
            ts = _now()
            row = con.execute('SELECT * FROM loop_feedback_review WHERE feedback_id=?', (id,)).fetchone()
            if row and row['review_state'] == 'pending':
                if decision == 'approve':
                    return self._accept_feedback(con, id, self.get_event(row['recommendation_id']), ts, approved=True)
                con.execute('UPDATE loop_feedback_review SET review_state=\'rejected\',reviewed_at=? WHERE feedback_id=?', (ts, id))
                return {'id': id, 'saved': True, 'applied': False, 'status': 'rejected'}
            proposal = con.execute('SELECT * FROM ontology_change_proposals WHERE proposal_id=? AND status=\'proposed\'', (id,)).fetchone()
            if proposal:
                if decision == 'approve':
                    sources = json.loads(proposal['source_concepts'])
                    targets = [c['id'] for c in json.loads(proposal['target_concepts'])]
                    self._check_proposal(con, sources, targets)
                    self._approve_concepts(con, proposal, sources, targets, ts)
                else:
                    con.execute('UPDATE ontology_change_proposals SET status=\'rejected\',decided_at=? WHERE proposal_id=?', (ts, id))
                return self._proposal_output(con.execute('SELECT * FROM ontology_change_proposals WHERE proposal_id=?', (id,)).fetchone())
            if decision == 'reject' and re.fullmatch(r'migration-\d+', id):
                count = con.execute('UPDATE review_queue SET status=\'dismissed\',resolved_at=? '
                                    'WHERE review_id=? AND status=\'open\'', (ts, id.split('-')[1])).rowcount
                if count:
                    return {'id': id, 'saved': True, 'status': 'dismissed'}
            return {'id': id, 'saved': False, 'message': 'No actionable pending review with this ID.'}

    @staticmethod
    def _approve_concepts(con, proposal, sources, targets, ts):
        prev = concept_ext.current_version(con)
        version = f"v{len(concept_ext.version_order(con)) + 1}"
        proposal_id = proposal['proposal_id']
        kind = proposal['kind']
        con.execute('UPDATE ontology_versions SET status=\'superseded\' WHERE version=?', (prev,))
        con.execute('INSERT INTO ontology_versions VALUES (?,?,?,?)', (version, ts, proposal_id, 'current'))
        existing = [r[0] for r in con.execute('SELECT node_id FROM ontology_nodes WHERE deprecated_in IS NULL')]
        con.executemany('INSERT INTO ontology_nodes(node_id,tenant_id,class,label,ontology_version) VALUES (?,?,?,?,?)',
                        ((value, TENANT, 'Class', value, version) for value in targets))
        con.executemany('UPDATE ontology_nodes SET deprecated_in=? WHERE node_id=?', ((version, c) for c in sources))
        mappings = [(prev, version, c, c, 'same', proposal_id) for c in existing if c not in sources]
        relation = 'split_into' if kind == 'split' else 'merged_into'
        mappings.extend((prev, version, source, target, relation, proposal_id) for source in sources for target in targets)
        con.executemany('INSERT INTO ontology_migrations(from_version,to_version,old_concept,new_concept,mapping,note) '
                        'VALUES (?,?,?,?,?,?)', mappings)
        con.execute('UPDATE ontology_change_proposals SET status=\'approved\',decided_at=?,applied_version=? WHERE proposal_id=?',
                    (ts, version, proposal_id))

    def status(self):
        con = self._con
        return {'backend': self.name, 'enabled': True, 'scope': self.scope,
                'events': con.execute('SELECT count(*) FROM events').fetchone()[0],
                'engrams': dict(con.execute('SELECT status,count(*) FROM engrams GROUP BY status')),
                'pending_reviews': len(self.review_queue()), 'scheme_version': concept_ext.current_version(con)}

    def search(self, query):
        query = _scrub(query).strip().casefold()
        if not query:
            return []
        args = SimpleNamespace(tenant=TENANT, share='', scope=self.scope, task=query, include_candidates=False, k=100000)
        matches = []
        for score, engram in engine.rank(self._con, args):
            if query in f"{engram['trigger_context']} {engram['rule_content']}".casefold():
                matches.append({'id': engram['engram_id'], 'task_type': engram['trigger_context'],
                                'classification': engram['rule_content'], 'score': score})
                if len(matches) >= 20:
                    break
        return matches

    def export_rdf(self, path):
        from .rdf import export
        destination = Path(path).resolve()
        if (destination.parent == self.path.parent.resolve()
                and re.fullmatch(r'[a-f0-9]{64}\.sqlite3(?:-(?:journal|wal|shm))?', destination.name)):
            raise ValueError('RDF output must be separate from the memory database.')
        with self._tx(write=False) as con:
            return export(con, path, scope_key=self.path.stem)

    def close(self):
        self._con.close()
