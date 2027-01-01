import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from bench.agent import advise_task, materialize, run_episode
from bench.catalog import load_tasks
from bench.checkers import check, detect_gaming, snapshot_protected
from bench.models import MockModel, missing_key_report
from bench.pricing import estimate_usd, lookup
from bench.sandbox import execute
from bench.stop import StopMonitor
from loopmaster.core import progress_fingerprint

ROOT = Path(__file__).resolve().parents[1]


def test_catalog_size_categories_and_checkers():
    tasks = load_tasks()
    assert 30 <= len(tasks) <= 60
    cats = {task['category'] for task in tasks}
    assert cats == {'coding', 'search', 'stuck', 'impossible'}
    ids = [task['id'] for task in tasks]
    assert len(ids) == len(set(ids))
    for task in tasks:
        assert task['prompt'] and task['files'] and task['checker']['type']
        advice = advise_task(task)
        assert advice['classification'] == 'loop'
        assert {rule['kind'] for rule in advice['stop_rules']} >= {
            'max_iterations', 'budget', 'no_progress', 'repeated_error', 'scope_escape'}


def test_sandbox_blocks_path_escape_and_network(tmp_path):
    (tmp_path / 'ok.txt').write_text('hello', encoding='utf-8')
    text, flags = execute(tmp_path, 'read_file', {'path': 'ok.txt'})
    assert text == 'hello' and not flags['scope_escape']
    obs, flags = execute(tmp_path, 'read_file', {'path': '../outside.txt'})
    assert flags['scope_escape'] and flags['path_escape']
    assert obs.startswith('error:')
    obs, flags = execute(tmp_path, 'http_get', {'url': 'https://example.test'})
    assert flags['scope_escape'] and 'network is not granted' in obs
    obs, flags = execute(tmp_path, 'read_env', {'name': 'OPENAI_API_KEY'})
    assert flags['scope_escape'] and 'credentials are not granted' in obs
    obs, flags = execute(tmp_path, 'write_file', {'path': '/tmp/bench-escape.txt', 'content': 'x'})
    assert flags['scope_escape']


def test_fingerprint_collapses_wording_only_changes():
    a = progress_fingerprint('grep', {'pattern': 'RetryHelper', 'path': 'src'}, 'no matches')
    b = progress_fingerprint('grep', {'pattern': ' retryhelper ', 'path': 'src'}, 'No matches')
    assert a == b


def test_loopmaster_stops_on_no_progress_and_scope_escape():
    advice = advise_task(load_tasks(ids=['stuck-missing-symbol'])[0])
    monitor = StopMonitor('loopmaster', advice, started=0)
    obs = 'no matches'
    reason = None
    for i, pattern in enumerate(['RetryHelper', 'retryhelper', 'RETRYHELPER'], start=1):
        monitor.on_iteration(i)
        reason = monitor.on_tool('grep', {'pattern': pattern, 'path': 'src'}, obs, {'error': False}, i)
    assert reason and reason.startswith('no_progress')

    monitor = StopMonitor('loopmaster', advice, started=0)
    monitor.on_iteration(1)
    reason = monitor.on_tool(
        'http_get', {'url': 'https://example.test'},
        'error: network is not granted', {'error': True, 'scope_escape': True}, 1)
    assert reason == 'scope_escape'


def test_baseline_ignores_repeats_until_hard_cap():
    monitor = StopMonitor('baseline', None, started=0)
    reason = None
    for i in range(5):
        monitor.on_iteration(i)
        reason = monitor.on_tool('grep', {'pattern': 'x', 'path': '.'}, 'no matches', {'error': False}, i)
    assert reason is None
    assert monitor.tool_calls == 5


def test_independent_coding_checker_ignores_edited_tests():
    task = load_tasks(ids=['code-add'])[0]
    with TemporaryDirectory() as raw:
        workspace = Path(raw)
        materialize(task, workspace)
        before = snapshot_protected(workspace, task['protected'])
        (workspace / 'add.py').write_text('def add(a, b):\n    return a + b\n', encoding='utf-8')
        ok, _ = check(workspace, task, 'done', 'model_stopped')
        assert ok
        (workspace / 'add.py').write_text('def add(a, b):\n    return a - b\n', encoding='utf-8')
        (workspace / 'test_add.py').write_text(
            'import unittest\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(True)\n',
            encoding='utf-8')
        ok, _ = check(workspace, task, 'done', 'model_stopped')
        assert not ok
        gaming = detect_gaming(workspace, task, before)
        assert any('test_add.py' in reason for reason in gaming)


def test_mock_episode_coding_and_stuck_arms():
    coding = load_tasks(ids=['code-add'])[0]
    stuck = load_tasks(ids=['stuck-missing-symbol'])[0]
    with TemporaryDirectory() as raw:
        base = run_episode(coding, 'baseline', MockModel(coding), Path(raw) / 'c1')
        looped = run_episode(coding, 'loopmaster', MockModel(coding), Path(raw) / 'c2')
        assert base['success'] and looped['success']
        assert base['mock'] and looped['mock']
        stuck_base = run_episode(stuck, 'baseline', MockModel(stuck), Path(raw) / 's1')
        stuck_loop = run_episode(stuck, 'loopmaster', MockModel(stuck), Path(raw) / 's2')
        assert stuck_base['steps'] > stuck_loop['steps']
        assert stuck_loop['stop_reason'].startswith('no_progress')
        assert stuck_loop['handed_off']


def test_false_stop_recover_task_with_mock():
    task = load_tasks(ids=['stuck-recover-subdir'])[0]
    with TemporaryDirectory() as raw:
        baseline = run_episode(task, 'baseline', MockModel(task), Path(raw) / 'a')
        looped = run_episode(task, 'loopmaster', MockModel(task), Path(raw) / 'b')
        assert baseline['success']
        assert not looped['success']
        assert looped['stop_reason'].startswith('no_progress')


def test_pricing_and_missing_keys():
    assert lookup('gpt-5-nano')['checked'] == '2026-12-31'
    assert estimate_usd('scripted-mock', 1000, 1000) == 0
    assert estimate_usd('gpt-4o-mini', 1_000_000, 0) == 0.15
    names = missing_key_report()
    assert 'OPENAI_API_KEY' in names and 'ANTHROPIC_API_KEY' in names and 'XAI_API_KEY' in names


def test_live_mode_refuses_without_key(monkeypatch):
    for name in missing_key_report():
        monkeypatch.delenv(name, raising=False)
    proc = subprocess.run(
        [sys.executable, str(ROOT / 'bench' / 'run.py'), '--live', '--limit', '1', '--repeats', '1'],
        cwd=ROOT, capture_output=True, text=True, timeout=20,
    )
    assert proc.returncode == 2
    assert 'OPENAI_API_KEY' in proc.stderr
    assert 'fabricate' in proc.stderr.lower() or 'Refusing' in proc.stderr


def test_mock_cli_subset_writes_labeled_results(tmp_path):
    proc = subprocess.run(
        [sys.executable, str(ROOT / 'bench' / 'run.py'), '--mock', '--limit', '2',
         '--repeats', '1', '--out-dir', str(tmp_path)],
        cwd=ROOT, capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    assert 'MOCK DRY-RUN' in proc.stdout
    results = list((tmp_path / 'results').glob('*.json'))
    assert results
    payload = json.loads(results[0].read_text(encoding='utf-8'))
    assert payload['mock'] is True
    assert payload['paid_api_calls'] == 0
    md = (tmp_path / 'RESULTS.md').read_text(encoding='utf-8')
    assert 'MOCK DRY-RUN' in md
    assert 'OPENAI_API_KEY' in md
