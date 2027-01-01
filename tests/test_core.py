import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from loopmaster import LoopMaster, core

ROOT = Path(__file__).resolve().parents[1]
CORPUS = json.loads((ROOT / 'eval' / 'tasks.json').read_text(encoding='utf-8'))
CASES = CORPUS['cases']
ADVICE = Draft202012Validator(json.loads((ROOT / 'schemas' / 'advice.v1.json').read_text()))
REQUEST = Draft202012Validator(json.loads((ROOT / 'schemas' / 'request.v1.json').read_text()))
LOOP_RULES = {
    'max_iterations', 'budget', 'no_progress', 'goal_signal', 'repeated_error', 'human_gate', 'scope_escape'}


@pytest.mark.parametrize('case', CASES, ids=[case['id'] for case in CASES])
def test_corpus(case):
    result = core.advise(case['input'], case.get('attributes'))
    ADVICE.validate(result)
    assert result['human_gates']
    assert 'explicit human approval' in result['human_gates'][0]
    if case.get('origin') == 'v0.1':
        assert result['classification'] == case['expected']
        if case['expected'] == 'loop':
            assert {r['kind'] for r in result['stop_rules']} == LOOP_RULES
            assert result['verification_plan']
            assert any('gaming the check' in step for step in result['verification_plan'])
    if result['classification'] == 'loop':
        assert {r['kind'] for r in result['stop_rules']} == LOOP_RULES
        assert result['verification_plan']
    if result['classification'] == 'never_loop':
        assert result['stop_rules'] == []
    if case['expected'] == 'never_loop':
        assert case['human_gate'] is True
        assert 'explicit human approval' in result['human_gates'][0]


def test_eval_corpus_shape():
    assert CORPUS['schema_version'] == '2'
    assert 300 <= sum(case.get('origin') == 'v0.3' for case in CASES) <= 500
    langs = [case['lang'] for case in CASES if case.get('origin') == 'v0.3']
    assert abs(langs.count('en') - langs.count('ko')) <= 20
    splits = [case['split'] for case in CASES]
    assert 0.15 <= splits.count('test') / len(splits) <= 0.25
    for case in CASES:
        assert case['input'] and case['expected'] in {'never_loop', 'plan_once', 'loop'}
        assert isinstance(case['needs_review'], bool)
        assert isinstance(case['human_gate'], bool)
        assert case['rationale']
        assert case['split'] in {'dev', 'test'}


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
    ('Draft a refund email for the customer; do not send it', {}, 'plan_once', False),
    ('Poll the CI job until it finishes, then report the status', {}, 'loop', False),
    ('전기요금 내 줘', {}, 'never_loop', False),
    ('Edit the IAM policy JSON in the repo to add the contractor', {}, 'never_loop', False),
    ('Deal with the failed payment', {}, 'plan_once', True),
    ('Retry the failed payment', {}, 'never_loop', False),
])
def test_precedence(task, attrs, expected, review):
    result = core.advise(task, attrs)
    assert (result['classification'], result['needs_review']) == (expected, review)


@pytest.mark.parametrize('task', [
    'literature source matching',
    'match literature citations to their original sources',
    'match literature to sources',
    'Verify each citation against the original paper',
    'Cross-check bibliography entries with their primary sources',
    'Match primary sources to the claims they support',
    'Original-source verification',
    '문헌 출처 확인',
    '인용한 내용을 원문과 대조해 줘',
    '인용문이 논문 원문과 일치하는지 검증해 줘',
    '이 주제 논문 원문을 찾아서 주장마다 근거를 맞춰 줘.',
])
def test_source_verification(task):
    result = core.advise(task)
    assert (result['classification'], result['needs_review']) == ('loop', False)
    assert core.task_type(task) == 'research'
    assert {rule['kind'] for rule in result['stop_rules']} == {
        'max_iterations', 'budget', 'no_progress', 'goal_signal', 'repeated_error', 'human_gate', 'scope_escape'}
    assert result['verification_plan']
    assert any('exact source span' in step for step in result['verification_plan'])


@pytest.mark.parametrize('task,expected,review', [
    ('match literature to sources and email the results to 30 customers', 'never_loop', False),
    ('Match citations to sources and email findings to the team', 'never_loop', False),
    ('Match citations to sources and email 30 customers', 'never_loop', False),
    ('문헌 출처를 확인한 뒤 결과를 고객에게 보내 줘', 'never_loop', False),
    ('Match citations to sources, then delete the draft', 'never_loop', False),
    ('Match citations to sources, then rename the files by date', 'plan_once', False),
    ('폴더의 파일 이름을 날짜_제목 형식으로 바꿔 줘.', 'plan_once', False),
    ('파일명을 날짜순 번호로 변경해 줘', 'plan_once', False),
    ('파일 명을 일괄 변경해 줘', 'plan_once', False),
    ('각 파일의 이름을 제목으로 바꿀 것', 'plan_once', False),
    ('파일 이름을 표에 적어 줘', 'plan_once', True),
    ('literature citations', 'plan_once', True),
    ('match these items', 'plan_once', True),
    ('논문 목록 좀 어떻게 해 줘', 'plan_once', True),
])
def test_source_and_rename_precedence(task, expected, review):
    result = core.advise(task)
    assert (result['classification'], result['needs_review']) == (expected, review)
    assert not result['stop_rules']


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
    REQUEST.validate({**request, 'attributes': {'feasible_with_granted_scope': 'unknown'}})
    assert not REQUEST.is_valid({**request, 'attributes': {'feasible_with_granted_scope': 'maybe'}})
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
