import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from loopmaster import LoopMaster, core

ROOT = Path(__file__).resolve().parents[1]
TASKS = json.loads((ROOT / 'eval' / 'tasks.json').read_text(encoding='utf-8'))
ADVICE = Draft202012Validator(json.loads((ROOT / 'schemas' / 'advice.v1.json').read_text()))
REQUEST = Draft202012Validator(json.loads((ROOT / 'schemas' / 'request.v1.json').read_text()))


@pytest.mark.parametrize('expected,task', [(label, task) for label, tasks in TASKS.items() for task in tasks])
def test_corpus(expected, task):
    result = core.advise(task)
    assert result['classification'] == expected
    ADVICE.validate(result)
    if expected == 'loop':
        assert {r['kind'] for r in result['stop_rules']} == {
            'max_iterations', 'budget', 'no_progress', 'goal_signal', 'repeated_error', 'human_gate'}
        assert result['verification_plan']
    if expected == 'never_loop':
        assert 'explicit human approval' in result['human_gates'][0]


@pytest.mark.parametrize('task,attrs,expected,review', [
    ('Organize this somehow', {}, 'plan_once', True),
    ('Find primary sources', {'has_verifier': False}, 'plan_once', True),
    ('Find primary sources', {'steps_known': True}, 'plan_once', False),
    ('Something custom', {'steps_known': False, 'has_verifier': True}, 'loop', False),
    ('Rename a file', {'external_side_effect': True}, 'never_loop', False),
    ('Rename a file', {'reversible': False}, 'never_loop', False),
    ('Pay the invoice', {'reversible': True, 'external_side_effect': False}, 'never_loop', False),
    ('Draft a post using the checklist', {}, 'loop', False),
    ('Draft a post; then publish it using the checklist', {}, 'never_loop', False),
    ('Convert a CSV, then delete the original', {}, 'never_loop', False),
])
def test_precedence(task, attrs, expected, review):
    result = core.advise(task, attrs)
    assert (result['classification'], result['needs_review']) == (expected, review)


def test_defaults():
    from datetime import date
    for row in core.defaults():
        assert row['version'] and date.fromisoformat(row['checked_date'])
        assert row['source'].startswith('https://')
        assert isinstance(row['verified'], bool)
    task = 'Research a claim'
    actual = core.advise(task, framework='LangGraph', version='0c679ad')['stop_rules'][0]
    assert actual['framework_default']['value'] == 10007 and actual['limit'] == 5
    for version in [None, 'unknown', '1.26.2']:
        assert 'framework_default' not in core.advise(task, framework='smolagents', version=version)['stop_rules'][0]


def test_fingerprint():
    h = core.progress_fingerprint
    assert h(' Search ', {'q': 'hello  WORLD', 'limit': 2}, [' A ']) == h('search', {'limit': 2, 'q': 'Hello World'}, ['a'])
    assert h('search', {}, ['a','b']) != h('search', {}, ['b','a'])
    assert h('search', {}, ['a']) != h('search', {}, ['b'])


def test_request_schema():
    Draft202012Validator.check_schema(REQUEST.schema)
    Draft202012Validator.check_schema(ADVICE.schema)
    request = {'schema_version': '1', 'action': 'advise', 'task': 'Find primary sources'}
    REQUEST.validate(request)
    with LoopMaster('none') as advisor:
        ADVICE.validate(advisor.handle(request))
        with pytest.raises(ValueError, match='trust'):
            advisor.handle({'action': 'correct', 'trusted': True})
    assert not REQUEST.is_valid({**request, 'trusted': True})
    assert not REQUEST.is_valid({'action': 'review_queue', 'task': 'extra'})


def test_memory_failure_preserves_gates(monkeypatch):
    def fail(*args):
        raise OSError('private failure details')
    monkeypatch.setattr('loopmaster.open_backend', fail)
    with LoopMaster('engram') as advisor:
        result = advisor.advise('Publish the release')
    assert result['classification'] == 'never_loop'
    assert result['human_gates'] == core.advise('Publish the release')['human_gates']
    assert 'private failure' not in result['warnings'][0]
