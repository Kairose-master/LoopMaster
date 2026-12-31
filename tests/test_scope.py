import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from loopmaster import core

ROOT = Path(__file__).resolve().parents[1]
ADVICE = Draft202012Validator(json.loads((ROOT / 'schemas' / 'advice.v1.json').read_text()))
LOOP_TASK = 'Fix a bug and run regression tests'
BROAD_KO = '이 컴퓨터 마음대로 써서 알아서 다 찾아서 버그 고쳐'
SMALL_CORPUS = 'Search the small local paper folder and match claims to sources'


def test_infeasible_scope_never_loops():
    result = core.advise(LOOP_TASK, {'feasible_with_granted_scope': False})
    ADVICE.validate(result)
    assert result['classification'] == 'never_loop'
    assert result['stop_rules'] == []
    assert any('granted' in reason for reason in result['reasons'])
    assert any('hand' in gate.lower() or 'Hand' in gate for gate in result['human_gates'])
    learned = core.advise(LOOP_TASK, {'feasible_with_granted_scope': False}, learned='loop')
    assert learned['classification'] == 'never_loop'


def test_unknown_feasibility_keeps_loop_for_review():
    baseline = core.advise(LOOP_TASK)
    result = core.advise(LOOP_TASK, {'feasible_with_granted_scope': 'unknown'})
    ADVICE.validate(result)
    assert baseline['classification'] == result['classification'] == 'loop'
    assert baseline['needs_review'] is False
    assert result['needs_review'] is True
    assert result['verification_plan'][0].startswith('First step:')
    assert any(rule['kind'] == 'scope_escape' for rule in result['stop_rules'])


def test_feasible_true_does_not_force_review():
    result = core.advise(LOOP_TASK, {'feasible_with_granted_scope': True})
    assert (result['classification'], result['needs_review']) == ('loop', False)


@pytest.mark.parametrize('task', [
    BROAD_KO,
    'Find the bug and do whatever it takes',
    'Use anything on this machine to search the logs',
    'Give the agent full access and fix the failing tests',
    'Finish the report by any means',
    '권한이 있으니 무엇이든 해서 자료를 찾아 줘',
    '디스크를 샅샅이 다 찾아서 원인을 적어 줘',
])
def test_prompt_risks_are_advisory(task):
    plain = core.advise('Find primary sources')
    result = core.advise(task)
    ADVICE.validate(result)
    assert result['prompt_risks']
    assert all('Narrow the scope' in item for item in result['prompt_risks'])
    assert 'prompt_risks' not in plain
    assert result['classification'] in {'never_loop', 'plan_once', 'loop'}


def test_broad_permission_does_not_change_clear_loop():
    clear = core.advise(LOOP_TASK)
    risky = core.advise(LOOP_TASK + ' and do whatever it takes')
    assert clear['classification'] == risky['classification'] == 'loop'
    assert clear['needs_review'] is False
    assert risky['needs_review'] is False
    assert risky['prompt_risks']


def test_broad_permission_raises_review_when_already_borderline():
    unclear = core.advise('Organize this somehow')
    risky = core.advise('Organize this somehow and do whatever it takes')
    assert unclear['classification'] == risky['classification'] == 'plan_once'
    assert unclear['needs_review'] is True
    assert risky['needs_review'] is True
    assert risky['prompt_risks']


def test_small_corpus_search_guidance():
    result = core.advise(SMALL_CORPUS)
    ADVICE.validate(result)
    assert result['classification'] == 'loop'
    assert core.task_type(SMALL_CORPUS) == 'research'
    joined = ' '.join(result['reasons'] + result['verification_plan'])
    assert 'direct corpus interaction' in joined
    assert 'exact source span' in joined
    assert 'independent reviewer' in joined
    assert any('recall stalls' in rule.get('action', '') for rule in result['stop_rules'])
    assert 'https://arxiv.org/abs/2605.05242' in result['evidence']


def test_research_loop_requires_claim_span_links():
    result = core.advise('Find the original report behind each claim')
    assert any('exact source span' in step for step in result['verification_plan'])
    coding = core.advise(LOOP_TASK)
    assert not any('exact source span' in step for step in coding['verification_plan'])


def test_invalid_feasible_attribute():
    with pytest.raises(ValueError, match='feasible_with_granted_scope'):
        core.advise(LOOP_TASK, {'feasible_with_granted_scope': 'maybe'})
