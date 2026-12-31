import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'docs' / 'demo' / 'stuck_loop.py'


def run_demo(*args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=ROOT, capture_output=True, text=True, check=True, timeout=20,
    )


def test_stuck_loop_demo_is_deterministic_and_stops_early():
    first = json.loads(run_demo('--json').stdout)
    second = json.loads(run_demo('--json').stdout)
    assert first == second
    assert first['simulation'] is True
    assert first['paid_api_calls'] == 0
    assert first['classification'] == 'loop'
    assert first['without']['steps'] == 12
    assert first['without']['reason'].startswith('hard_cap')
    assert first['with']['steps'] == 3
    assert first['with']['reason'].startswith('no_progress')
    assert first['saved_steps'] == 9
    assert first['saved_simulated_tokens'] > 0
    fingerprints = {step['fingerprint'] for step in first['with']['trace']}
    assert len(fingerprints) == 1
    text = run_demo().stdout
    assert 'SIMULATION' in text
    assert 'WITHOUT LoopMaster stop rules' in text
    assert 'WITH LoopMaster stop rules' in text
    assert str(first['without']['simulated_tokens']) in text
    assert str(first['with']['simulated_tokens']) in text
