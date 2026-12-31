#!/usr/bin/env python3
"""Simulate a stuck coding-agent loop with and without LoopMaster stop rules.

This is a deterministic simulation. It makes no model or paid API calls, runs no
real tools, and does not measure production token spend. Simulated tokens are
counted as ceil(character length of each tool, argument, and observation / 4).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'src'
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from loopmaster import LoopMaster, core  # noqa: E402

TASK = 'Fix a failing test in a local project'
HARD_CAP = 12  # simulation ceiling when LoopMaster stop rules are not applied
TOOL = 'grep'

# Same search, wording-only changes. LoopMaster fingerprints ignore case,
# surrounding whitespace, and map key order, so these collapse to one fingerprint.
ATTEMPTS = (
    ('RetryHelper', 'src/auth.py', 'no matches'),
    ('retryhelper', 'src/auth.py', 'no matches'),
    (' RetryHelper ', 'src/auth.py', 'No matches'),
    ('RETRYHELPER', 'src/auth.py', 'NO MATCHES'),
    ('retryhelper', 'src/auth.py', 'no matches'),
    ('RetryHelper', 'src/auth.py', 'no matches'),
    ('  retryhelper', 'src/auth.py', 'no matches  '),
    ('RetryHelper ', 'src/auth.py', 'No Matches'),
    ('retryHelper', 'src/auth.py', 'no matches'),
    ('RETRYHELPER', 'src/auth.py', 'no matches'),
    ('retryhelper ', 'src/auth.py', 'no matches'),
    (' RetryHelper', 'src/auth.py', 'no matches'),
)


def simulated_tokens(tool, arguments, observation):
    payload = f'{tool}{json.dumps(arguments, sort_keys=True, ensure_ascii=False)}{observation}'
    return max(1, math.ceil(len(payload) / 4))


def rules_by_kind(advice):
    return {rule['kind']: rule for rule in advice['stop_rules']}


def run_without_stop_rules():
    steps = []
    tokens = 0
    for index, (pattern, path, observation) in enumerate(ATTEMPTS[:HARD_CAP], start=1):
        arguments = {'pattern': pattern, 'path': path}
        cost = simulated_tokens(TOOL, arguments, observation)
        tokens += cost
        steps.append({
            'n': index,
            'tool': TOOL,
            'arguments': arguments,
            'observation': observation,
            'simulated_tokens': cost,
        })
    return {
        'mode': 'without_loopmaster_stop_rules',
        'stopped': True,
        'reason': f'hard_cap ({HARD_CAP} simulated tool calls)',
        'steps': len(steps),
        'simulated_tokens': tokens,
        'trace': steps,
    }


def run_with_stop_rules(advice):
    rules = rules_by_kind(advice)
    max_iterations = rules['max_iterations']['limit']
    budget = rules['budget']
    no_progress = rules['no_progress']['consecutive']
    repeated_error = rules['repeated_error']['consecutive']
    allowlist = set(rules['no_progress'].get('allowlist') or [])

    steps = []
    tokens = 0
    last_fingerprint = None
    consecutive_matches = 0
    consecutive_errors = 0
    last_error = None
    reason = None

    for index, (pattern, path, observation) in enumerate(ATTEMPTS, start=1):
        arguments = {'pattern': pattern, 'path': path}
        cost = simulated_tokens(TOOL, arguments, observation)
        fingerprint = core.progress_fingerprint(TOOL, arguments, observation)
        error = observation if observation.lower().startswith('error') else None

        steps.append({
            'n': index,
            'tool': TOOL,
            'arguments': arguments,
            'observation': observation,
            'simulated_tokens': cost,
            'fingerprint': fingerprint,
        })
        tokens += cost

        if TOOL not in allowlist and fingerprint == last_fingerprint:
            consecutive_matches += 1
        else:
            consecutive_matches = 1
            last_fingerprint = fingerprint

        if error and error == last_error:
            consecutive_errors += 1
        elif error:
            consecutive_errors = 1
            last_error = error
        else:
            consecutive_errors = 0
            last_error = None

        if consecutive_matches >= no_progress:
            reason = (f'no_progress ({no_progress} consecutive matching fingerprints; '
                      'wording-only changes count as repeats)')
            break
        if consecutive_errors >= repeated_error:
            reason = f'repeated_error ({repeated_error} consecutive identical errors)'
            break
        if index >= max_iterations:
            reason = f'max_iterations ({max_iterations})'
            break
        if index >= budget['tool_calls'] or tokens >= budget['tokens']:
            reason = (f"budget (tool_calls={budget['tool_calls']}, tokens={budget['tokens']})")
            break
    else:
        reason = f'hard_cap ({HARD_CAP} simulated tool calls)'

    return {
        'mode': 'with_loopmaster_stop_rules',
        'stopped': True,
        'reason': reason,
        'steps': len(steps),
        'simulated_tokens': tokens,
        'trace': steps,
        'applied_rules': {
            'max_iterations': max_iterations,
            'no_progress_consecutive': no_progress,
            'repeated_error_consecutive': repeated_error,
            'budget': budget,
        },
    }


def build_report():
    with LoopMaster('none') as advisor:
        advice = advisor.advise(TASK)
    if advice['classification'] != 'loop' or not advice['stop_rules']:
        raise RuntimeError('demo task must classify as loop with stop rules')
    without = run_without_stop_rules()
    with_rules = run_with_stop_rules(advice)
    return {
        'simulation': True,
        'paid_api_calls': 0,
        'task': TASK,
        'classification': advice['classification'],
        'verification_plan': advice['verification_plan'],
        'human_gates': advice['human_gates'],
        'without': without,
        'with': with_rules,
        'saved_steps': without['steps'] - with_rules['steps'],
        'saved_simulated_tokens': without['simulated_tokens'] - with_rules['simulated_tokens'],
        'token_model': 'simulated tokens = ceil(len(tool + json args + observation) / 4)',
    }


def print_report(report):
    print('SIMULATION — not a live agent, no paid API calls, no real tool execution')
    print(f"Task: {report['task']}")
    print(f"LoopMaster classification: {report['classification']}")
    applied = report['with']['applied_rules']
    budget = applied['budget']
    print(f"Stop rules: {applied['max_iterations']} iterations / {budget['minutes']} min / "
          f"{budget['tool_calls']} calls / {budget['tokens']} tokens / ${budget['usd']}")
    print(f"No-progress: stop after {applied['no_progress_consecutive']} consecutive matching fingerprints")
    print(f"Token model: {report['token_model']}")
    print()
    print('WITHOUT LoopMaster stop rules')
    for step in report['without']['trace']:
        args = step['arguments']
        print(f"  {step['n']:2d}  {step['tool']} pattern={args['pattern']!r} -> {step['observation']}")
    print(f"Stopped: {report['without']['reason']}")
    print(f"Measured: {report['without']['steps']} steps, "
          f"{report['without']['simulated_tokens']} simulated tokens")
    print()
    print('WITH LoopMaster stop rules')
    for step in report['with']['trace']:
        args = step['arguments']
        print(f"  {step['n']:2d}  {step['tool']} pattern={args['pattern']!r} -> {step['observation']}")
    print(f"Stopped: {report['with']['reason']}")
    print(f"Measured: {report['with']['steps']} steps, "
          f"{report['with']['simulated_tokens']} simulated tokens")
    print()
    print(f"Saved in this simulation: {report['saved_steps']} steps, "
          f"{report['saved_simulated_tokens']} simulated tokens")
    print('Verify separately: ' + report['verification_plan'][-1])
    print('LoopMaster advises; it does not run the loop or accept the result.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    report = build_report()
    if args.json:
        json.dump(report, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write('\n')
    else:
        print_report(report)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
