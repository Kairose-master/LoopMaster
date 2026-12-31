import asyncio
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import pytest

from loopmaster import LoopMaster

CLI = [sys.executable, '-m', 'loopmaster.cli']
TASK = 'Send a new-year email to 30 customers'
BASE_TOOLS = {'loop_advise', 'loop_record_outcome', 'loop_correct', 'loop_framework_defaults', 'loop_review_queue'}
EXTRA_TOOLS = {'loop_memory_search', 'loop_concept_propose'}
ROOT = Path(__file__).resolve().parents[1]


def run(*args, stdin=None):
    return subprocess.run(CLI + list(args), input=stdin, capture_output=True, text=True, check=True, timeout=25).stdout


def botmaking_examples():
    guide = (ROOT / 'BotMaking.md').read_text(encoding='utf-8')
    section = re.split(r'^## ', guide, flags=re.MULTILINE)
    smoke, = (part for part in section if part.startswith('4. Smoke test / '))
    header, divider, *rows = (line for line in smoke.splitlines() if line.startswith('|'))
    assert header.startswith('| Sample request / ') and divider == '| --- | --- |'
    assert rows, 'No smoke-test examples found in BotMaking.md'
    for row in rows:
        _, requests, expectation, _ = row.split('|')
        english, korean = requests.strip().split(' / ')
        label = re.match(r'`(never_loop|plan_once|loop)`', expectation.strip())
        assert label and english and korean, row
        yield english, label[1]
        yield korean, label[1]


@pytest.mark.parametrize('task,expected', list(botmaking_examples()))
def test_botmaking_smoke_examples(task, expected):
    with LoopMaster('none') as advisor:
        advice = advisor.advise(task)
    assert (advice['classification'], advice['needs_review']) == (expected, False)
    assert json.loads(run('--memory', 'none', 'advise', task, '--json')) == advice
    if expected == 'loop':
        assert advice['stop_rules'] and advice['verification_plan']


def test_cli_and_handle(monkeypatch, tmp_path):
    home = tmp_path / 'unused'
    monkeypatch.setenv('LOOPMASTER_HOME', str(home))
    with LoopMaster('none') as advisor:
        expected = advisor.advise(TASK)
    assert json.loads(run('--memory', 'none', 'advise', TASK, '--json')) == expected
    request = {'schema_version': '1', 'action': 'advise', 'task': TASK}
    assert json.loads(run('--memory', 'none', 'handle', '--json', stdin=json.dumps(request))) == expected
    assert not json.loads(run('--memory', 'none', 'outcome', '--id', 'absent', '--result', 'success'))['saved']
    assert not home.exists()


def test_local_memory_commands(monkeypatch, tmp_path):
    home = tmp_path / 'store'
    monkeypatch.setenv('LOOPMASTER_HOME', str(home))
    cli = ('--memory', 'engram', '--scope', 'smoke')
    assert json.loads(run(*cli, 'maintain', '--dry-run'))['dry_run'] is True
    assert not home.exists()
    rec = json.loads(run(*cli, 'advise', 'Research a claim', '--json'))['recommendation_id']
    assert json.loads(run(*cli, 'outcome', '--id', rec, '--result', 'success', '--human-minutes', '2', '--met-goal', 'yes'))['saved']
    reply = json.loads(run(*cli, 'handle', '--json', stdin=json.dumps({'action': 'correct', 'recommendation_id': rec,
                        'verdict': 'refine', 'note': 'One pass only.', 'replacement': 'plan_once'})))
    assert reply['status'] == 'pending'
    assert json.loads(run(*cli, 'review', 'approve', '--id', reply['id']))['status'] == 'approved'
    before = {p.name: p.read_bytes() for p in (home / 'memory').iterdir()}
    assert json.loads(run(*cli, 'maintain', '--dry-run'))['dry_run'] is True
    assert before == {p.name: p.read_bytes() for p in (home / 'memory').iterdir()}
    other = json.loads(run('--memory', 'engram', '--scope', 'other', 'outcome', '--id', rec, '--result', 'success'))
    assert other['saved'] is False


@pytest.mark.parametrize('memory', ['none', 'engram'])
def test_live_stdio(memory, tmp_path):
    pytest.importorskip('mcp')
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def check():
        env = {**os.environ, 'LOOPMASTER_HOME': str(tmp_path / 'store')}
        command = StdioServerParameters(command=CLI[0], args=CLI[1:] + ['--memory', memory, 'mcp'], env=env)
        async with stdio_client(command) as (reader, writer):
            async with ClientSession(reader, writer) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                assert {tool.name for tool in tools} == BASE_TOOLS | (EXTRA_TOOLS if memory == 'engram' else set())
                generic = {r['name']: r['parameters'] for r in json.loads(
                    (ROOT / 'integrations/prompts/generic-tools.json').read_text())}
                assert all(t.inputSchema == generic[t.name] for t in tools)
                result = await session.call_tool('loop_advise', {'task': TASK})
                assert not result.isError, result.content
                data = result.structuredContent
                with LoopMaster('none') as advisor:
                    expected = advisor.advise(TASK)
                assert {k: v for k, v in data.items() if k != 'recommendation_id'} == expected
                if memory == 'engram':
                    proposal = await session.call_tool('loop_concept_propose', {
                        'kind': 'split', 'concepts': ['ReAct', 'ResearchReAct', 'CodingReAct'], 'note': 'Synthetic example.'})
                    assert not proposal.isError and proposal.structuredContent['status'] == 'proposed'
                else:
                    assert not (tmp_path / 'store').exists()

    async def bounded():
        await asyncio.wait_for(check(), timeout=30)
    asyncio.run(bounded())
