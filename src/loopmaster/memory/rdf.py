"""Optional offline RDF export and SHACL validation."""
from importlib.resources import files
import json
from pathlib import Path

LOOP = 'https://kairose-master.github.io/LoopMaster/ns#'
BASE = 'https://kairose-master.github.io/LoopMaster/data/'
CLASSIFICATIONS = {'loop': 'Loop', 'plan_once': 'PlanOnce', 'never_loop': 'NeverLoop'}
RULE_KINDS = {'maxiterations': 'MaxIterations', 'budget': 'Budget', 'noprogress': 'NoProgress',
              'goalsignal': 'GoalSignal', 'repeatederror': 'RepeatedError', 'humangate': 'HumanGate',
              'scopeescape': 'ScopeEscape'}


def export(con, path, *, scope_key='default'):
    try:
        from rdflib import Graph, Literal, Namespace, URIRef
        from rdflib.namespace import PROV, RDF, XSD
        from ._export_engram import E, _iri, export as upstream_export
    except ImportError as exc:
        raise RuntimeError('RDF export requires the loopmaster[rdf] extra.') from exc

    base = BASE + scope_key + '/'
    g: Graph = upstream_export(con, base=base)
    l = Namespace(LOOP)
    g.bind('loop', l)
    for row in con.execute('SELECT * FROM events'):
        ev = _iri(base, 'event', row['event_id'])
        data = json.loads(row['summary'])
        kind = row['activity']
        if row['source_ref'] and row['source_ref'].startswith(('https://', 'http://')):
            g.add((ev, l.source, URIRef(row['source_ref'])))
        if kind == 'advice':
            g.add((ev, RDF.type, l.LoopRecommendation))
            cls = CLASSIFICATIONS.get(data.get('classification'))
            if cls:
                g.add((ev, l.classification, l[cls]))
            task = _iri(base, 'task', row['event_id'])
            g.add((task, RDF.type, l.Task))
            g.add((ev, l.task, task))
            advice = data.get('advice') or {}
            if isinstance(advice, dict):
                _export_advice(g, base, l, ev, row['event_id'], advice)
        elif kind in ('outcome', 'correction'):
            g.add((ev, RDF.type, l.Outcome if kind == 'outcome' else l.UserCorrection))
            recommendation = data.get('recommendation_id') or data.get('id')
            if isinstance(recommendation, str):
                rec = _iri(base, 'event', recommendation)
                if (rec, RDF.type, E.RawEvent) in g:
                    g.add((ev, PROV.wasDerivedFrom, rec))
    for row in con.execute('SELECT * FROM engram_versions'):
        v = _iri(base, 'engram-version', row['version_id'])
        engram = _iri(base, 'engram', row['engram_id'])
        g.add((v, RDF.type, E.EngramVersion))
        g.add((v, E.versionOf, engram))
        g.add((v, PROV.generatedAtTime, Literal(row['ts'], datatype=XSD.dateTime)))
        if row['rule_content'] in CLASSIFICATIONS:
            g.add((v, l.classification, l[CLASSIFICATIONS[row['rule_content']]]))
        if row['reason'] == 'before evaluation-gated reconsolidation':
            activity = _iri(base, 'reconsolidation', row['version_id'])
            g.add((activity, RDF.type, E.Reconsolidation))
            g.add((activity, PROV.used, v))
            g.add((activity, PROV.generated, engram))
    for row in con.execute('SELECT * FROM event_labels WHERE supersedes IS NULL'):
        activity = _iri(base, 'capture-labeling', row['label_id'])
        g.add((activity, RDF.type, E.CaptureLabeling))
        g.add((activity, PROV.used, _iri(base, 'event', row['event_id'])))
        g.add((activity, PROV.generated, _iri(base, 'label', row['label_id'])))
    for row in con.execute('SELECT * FROM consolidation_runs WHERE dry_run=0'):
        activity = _iri(base, 'consolidation', row['run_id'])
        g.add((activity, RDF.type, E.Consolidation))
        g.add((activity, PROV.startedAtTime, Literal(row['started_at'], datatype=XSD.dateTime)))
    for row in con.execute('SELECT * FROM derivation_checks'):
        check = _iri(base, 'derivation-check', row['check_id'])
        g.add((check, RDF.type, E.DerivationCheck))
        g.add((check, E.checkedSubject, _iri(base, row['subject_kind'], row['subject_id'])))
        g.add((check, E.driftDetected, Literal(bool(row['drift']))))
    for row in con.execute('SELECT * FROM ontology_change_proposals'):
        p = _iri(base, 'proposal', row['proposal_id'])
        g.add((p, RDF.type, E.ConceptChangeProposal))
        g.add((p, PROV.generatedAtTime, Literal(row['created_at'], datatype=XSD.dateTime)))
        if row['applied_version']:
            g.add((_iri(base, 'scheme', row['applied_version']), E.fromProposal, p))
    for mid, note in con.execute('SELECT migration_id,note FROM ontology_migrations WHERE note IS NOT NULL'):
        g.add((_iri(base, 'mapping', mid), E.fromProposal, _iri(base, 'proposal', note)))
    _export_frameworks(g, base, l)
    path = Path(path)
    g.serialize(destination=str(path), format='turtle', encoding='utf-8')
    return {'saved': True, 'path': str(path), 'triples': len(g)}


def _export_advice(g, base, l, rec, event_id, advice):
    from rdflib import RDF
    from ._export_engram import _iri
    for field, cls, predicate, alt in (
        ('stop_rules', 'StopRule', l.stopRule, ()),
        ('verification_plan', 'VerificationCheck', l.verificationCheck, ('verification_checks', 'verification')),
        ('human_gates', 'HumanGate', l.humanGate, ()),
    ):
        items = advice.get(field)
        if items is None:
            items = next((advice[key] for key in alt if key in advice), None)
        if isinstance(items, dict):
            if field == 'stop_rules':
                items = [{'kind': key} for key in items]
            else:
                items = items.get('checks') or [items]
        if not isinstance(items, (list, tuple)):
            continue
        for index, item in enumerate(items):
            node = _iri(base, field, event_id, index)
            g.add((node, RDF.type, l[cls]))
            g.add((rec, predicate, node))
            if field == 'stop_rules':
                name = (item.get('kind') or item.get('type') or item.get('id') or item.get('name')) if isinstance(item, dict) else item
                if isinstance(name, str):
                    rule = RULE_KINDS.get(name.lower().replace('_', '').replace('-', ''))
                    if rule:
                        g.add((node, l.ruleKind, l[rule]))


def _export_frameworks(g, base, l):
    from rdflib import Literal, RDF, URIRef
    from rdflib.namespace import XSD
    from ._export_engram import _iri
    resource = files('loopmaster').joinpath('knowledge', 'framework_defaults.json')
    if not resource.is_file():
        return
    payload = json.loads(resource.read_text(encoding='utf-8'))
    if isinstance(payload, dict):
        payload = payload.get('defaults', ())
    for index, row in enumerate(payload):
        node = _iri(base, 'framework-default', index)
        g.add((node, RDF.type, l.FrameworkDefault))
        if version := row.get('version'):
            g.add((node, l.version, Literal(version)))
        if checked := row.get('checked_date') or row.get('checked_at') or row.get('checked'):
            g.add((node, l.checkedDate, Literal(checked, datatype=XSD.date)))
        if source := row.get('source_url') or row.get('source'):
            g.add((node, l.source, URIRef(source)))


def validate(path):
    try:
        from rdflib import Graph
        from pyshacl import validate as shacl_validate
    except ImportError as exc:
        raise RuntimeError('SHACL validation requires the loopmaster[rdf] extra.') from exc
    data = files('loopmaster.memory').joinpath('data')
    graph = Graph().parse(data=Path(path).read_bytes(), format='turtle')
    ontology, shapes = Graph(), Graph()
    for name in ('engram', 'loop'):
        ontology.parse(data=data.joinpath(name + '.ttl').read_bytes(), format='turtle')
        shapes.parse(data=data.joinpath(name + '.shacl.ttl').read_bytes(), format='turtle')
    conforms, _, report = shacl_validate(graph, shacl_graph=shapes, ont_graph=ontology, inference='rdfs')
    return {'conforms': bool(conforms), 'report': str(report)}
