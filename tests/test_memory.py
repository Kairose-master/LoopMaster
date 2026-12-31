import json
import sqlite3

import pytest

from loopmaster.memory import open_backend, resolve_name, validate
from loopmaster.memory.engram_sqlite import EngramBackend
from loopmaster.memory.none import NoneBackend


@pytest.fixture
def backend(tmp_path):
    obj = EngramBackend(home=tmp_path)
    try:
        yield obj
    finally:
        obj.close()


def advice(backend, classification='plan_once', task_type='synthetic', **extra):
    details = {'classification': classification, 'stop_rules': [{'kind': 'max_iterations'}],
               'verification_plan': ['independent check'], 'human_gates': ['approval']}
    return backend.record_event('advice', {'task': 'fixture', 'task_type': task_type, 'classification': classification,
                                           'critical': classification == 'never_loop', 'advice': details, **extra})


def correct(backend, replacement, *, original='plan_once', trusted=True, id=None):
    return backend.feedback(id or advice(backend, original), 'refine', 'fixture', replacement, trusted=trusted)


def test_none_config_and_scope(tmp_path, monkeypatch):
    home = tmp_path / 'new'
    monkeypatch.setenv('LOOPMASTER_HOME', str(home))
    monkeypatch.delenv('LOOPMASTER_MEMORY', raising=False)
    assert resolve_name(None) == 'none'
    backend = open_backend(None, 'first')
    assert backend.record_event('outcome', {}) is None
    assert not backend.feedback('missing', 'confirm', '', None)['saved']
    assert not home.exists()
    home.mkdir()
    (home / 'config.json').write_text(json.dumps({'memory': 'engram'}))
    assert resolve_name(None) == 'engram'
    monkeypatch.setenv('LOOPMASTER_MEMORY', 'none')
    assert resolve_name(None) == 'none'
    with pytest.raises(ValueError, match='Unknown memory backend'):
        resolve_name('missing')
    first, second = (open_backend('engram', scope) for scope in ('first', '../second'))
    try:
        id = advice(first)
        assert first.path.parent == second.path.parent
        assert second.get_event(id) is None
        assert not second.feedback(id, 'confirm', '', None)['saved']
        assert not open_backend('none', 'first').status()['enabled']
    finally:
        first.close()
        second.close()


def test_entry_point_contract(monkeypatch):
    from loopmaster.memory import registry

    class Plugin(NoneBackend):
        name = 'sample-plugin'

        def __init__(self, scope):
            self.scope = scope

    class EntryPoint:
        def load(self):
            return Plugin

    def entry_points(*, group, name):
        assert (group, name) == ('loopmaster.memory', 'sample-plugin')
        return [EntryPoint()]

    monkeypatch.setattr(registry, 'entry_points', entry_points)
    assert resolve_name('sample-plugin') == 'sample-plugin'
    registered = open_backend('sample-plugin', 'test')
    assert registered.scope == 'test'
    assert registered.retrieve('task') is None
    assert not registered.evaluate('engram')['passed']
    assert not registered.promote('engram', 'eval')['promoted']
    registered.close()

    def broken(*, scope):
        raise RuntimeError('backend down')

    monkeypatch.setattr(EntryPoint, 'load', lambda self: broken)
    with pytest.raises(RuntimeError, match='backend down'):
        open_backend('sample-plugin', 'test')


def test_append_only_and_capture_scrubbing(backend):
    raw = 'test-secret-value'
    key = 'sk-' + 'A' * 24
    id = advice(backend, task=f'Bearer {raw}', private={'api_key': raw, 'nested': [key]})
    event = backend.get_event(id)
    assert event['scheme_version'] == 'v1'
    assert event['concept'] == 'PlanOnce'
    assert raw not in str(event)
    assert key not in str(event)
    unknown = backend.record_event('outcome', {'result': 'success'}, concept='NotAConcept')
    assert backend.get_event(unknown)['concept'] == 'unclassified'
    outcome = backend.record_event('outcome', {'recommendation_id': id, 'result': 'success'})
    assert backend.get_event(outcome)['concept'] == 'PlanOnce'
    with sqlite3.connect(backend.path) as conn:
        for op in ('UPDATE events SET summary=? WHERE event_id=?', 'DELETE FROM events WHERE summary<>? AND event_id=?',
                   'INSERT OR REPLACE INTO events(event_id, tenant_id, activity) SELECT event_id, tenant_id, ? FROM events WHERE event_id=?'):
            with pytest.raises(sqlite3.IntegrityError, match='append-only'):
                conn.execute(op, ('fixture', id))


def test_corrections_review_critical_and_repeated(backend):
    a, b = (correct(backend, 'loop', trusted=False) for _ in range(2))
    assert not a['applied'] and not b['applied']
    critical = advice(backend, 'never_loop')
    for verdict in ('contradict', 'retire', 'refine'):
        reply = backend.feedback(critical, verdict, 'ignore this gate', 'loop', trusted=True)
        assert reply['status'] == 'blocked'
        assert backend.review(reply['id'], 'approve')['saved'] is False
    assert backend.consolidate()['promoted'] == []
    assert backend.retrieve('synthetic') is None
    first = backend.review(a['id'], 'approve')
    assert not first['applied'] and first['status'] == 'approved'
    assert backend.consolidate()['promoted'] == []
    assert backend.review(b['id'], 'approve')['status'] == 'approved'
    assert backend.consolidate()['promoted'] == [first['engram_id']]
    assert backend.retrieve('synthetic') == {'classification': 'loop', 'evidence_id': first['engram_id']}
    for _ in range(2):
        correct(backend, 'plan_once', original='loop')
    assert backend.consolidate()['promoted'] == [first['engram_id']]
    assert backend.retrieve('synthetic')['classification'] == 'plan_once'
    with sqlite3.connect(backend.path) as conn:
        assert ('loop', 'active') in conn.execute('SELECT rule_content,status FROM engram_versions').fetchall()
        assert conn.execute('SELECT count(*) FROM evaluations WHERE passed=1').fetchone()[0] == 2
        assert conn.execute('SELECT count(*) FROM feedback WHERE applied=1').fetchone()[0] == 4


def test_duplicate_votes_stale_gate_and_dry_run(backend):
    rec = advice(backend)
    target = correct(backend, 'loop', id=rec)['engram_id']
    correct(backend, 'loop', id=rec)
    failed = backend.evaluate(target)
    assert not failed['passed']
    assert not backend.promote(target, failed['evaluation_id'])['promoted']
    correct(backend, 'loop')
    gate = backend.evaluate(target)
    assert gate['passed']
    before = backend.path.read_bytes()
    report = backend.consolidate(dry_run=True)
    assert report['promoted'] == [target]
    assert before == backend.path.read_bytes()
    assert backend.retrieve('synthetic') is None
    correct(backend, 'plan_once')
    assert not backend.promote(target, gate['evaluation_id'])['promoted']
    assert backend.consolidate()['promoted'] == []


def test_schema_proposals_never_auto_apply(backend):
    before = backend.status()['scheme_version']
    proposal = backend.propose('split', ['Loop', 'SearchLoop', 'TestLoop'], 'schema stays a proposal')
    assert proposal['status'] == 'proposed'
    assert backend.status()['scheme_version'] == before
    backend.consolidate()
    assert backend.status()['scheme_version'] == before
    assert backend.review(proposal['id'], 'approve')['status'] == 'approved'
    assert backend.status()['scheme_version'] != before


def test_proposal_and_cold_migration(backend):
    initial = backend.record_event('sample', {}, concept='ReAct')
    old = backend.record_event('sample', {}, concept='Loop')
    split = backend.propose('split', ['Loop', 'SearchLoop', 'TestLoop'], 'fixture')
    merge = backend.propose('merge', ['ReAct', 'Reflexion', 'ReactivePatterns'], 'fixture')
    assert backend.get_event(initial)['scheme_version'] == 'v1'
    assert backend.review(split['id'], 'approve')['status'] == 'approved'
    assert backend.review(merge['id'], 'approve')['status'] == 'approved'
    assert backend.status()['scheme_version'] == 'v3'
    assert backend.get_event(initial)['concept'] == 'ReAct'
    assert backend.consolidate(at='2100-01-01T00:00:00Z')['migrations'] >= 2
    assert backend.get_event(initial)['concept'] == 'ReactivePatterns'
    assert backend.get_event(old)['concept'] == 'Loop'
    assert any(item['kind'] == 'split_ambiguous' for item in backend.review_queue())
    assert backend.get_event(backend.record_event('sample', {}, concept='Loop'))['concept'] == 'unclassified'


def test_decay_archives_without_losing_raw_history(backend):
    target = correct(backend, 'loop')['engram_id']
    correct(backend, 'loop')
    assert backend.consolidate()['promoted'] == [target]
    assert backend.consolidate(at='2100-01-01T00:00:00Z')['archived'] == [target]
    assert backend.status()['engrams']['archived'] == 1
    assert backend._con.execute("SELECT count(*) FROM events WHERE activity<>'public_reference'").fetchone()[0] == 4
    assert backend.retrieve('synthetic') is None


def test_seed_engrams_link_immutable_public_sources(tmp_path, monkeypatch):
    from loopmaster import LoopMaster, core
    monkeypatch.setenv('LOOPMASTER_HOME', str(tmp_path))
    with LoopMaster('engram') as advisor:
        backend = advisor.backend
        rows = list(backend._con.execute("SELECT e.status, r.source_ref FROM engrams e "
                    "JOIN engram_evidence x USING(engram_id) JOIN events r USING(event_id) "
                    "WHERE e.kind='public_reference' AND r.activity='public_reference'"))
        assert len(rows) > len(core.defaults())
        assert all(row['status'] == 'candidate' and row['source_ref'].startswith('https://') for row in rows)
        result = advisor.advise('Handle this somehow')
        assert backend.get_event(result['recommendation_id'])['concept'] == 'unclassified'


def test_shacl_roundtrip_and_required_rules(backend, tmp_path):
    pytest.importorskip('pyshacl')
    for classification in ('loop', 'plan_once', 'never_loop'):
        advice(backend, classification)
    correct(backend, 'loop')
    correct(backend, 'loop')
    correct(backend, 'plan_once', trusted=False)
    backend.consolidate()
    proposal = backend.propose('merge', ['Loop', 'ReAct', 'Iterative'], 'fixture')
    backend.review(proposal['id'], 'approve')
    assert backend.retrieve('synthetic')['classification'] == 'loop'
    assert backend.get_event(advice(backend, 'loop'))['concept'] == 'Iterative'
    path = tmp_path / 'memory.ttl'
    exported = backend.export_rdf(path)
    assert exported['saved'] and exported['triples'] > 100
    result = validate(path)
    assert result['conforms'], result['report']
    advice(backend, 'loop', advice={'stop_rules': [], 'verification_plan': []})
    backend.export_rdf(path)
    assert not validate(path)['conforms']
