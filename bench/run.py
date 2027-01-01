#!/usr/bin/env python3
"""Run the LoopMaster agent-loop benchmark.

Live mode needs an API key. Mock mode is a labeled dry-run with a scripted model.
"""
from __future__ import annotations

import argparse
from datetime import date
import os
from pathlib import Path
import sys
import time
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'src'
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from bench.agent import run_episode  # noqa: E402
from bench.catalog import load_tasks  # noqa: E402
from bench.models import available_providers, make_model, missing_key_report  # noqa: E402
from bench.pricing import PRICES  # noqa: E402
from bench.report import summarize, write_markdown, write_results  # noqa: E402

USD_CAP = 20.0
WALL_CAP_SECONDS = 2 * 60 * 60


def honest_summary(payload):
    summary = payload['summary']
    base = summary['baseline']
    looped = summary['loopmaster']
    fs = summary['false_stop']
    bits = []
    if payload['mock']:
        bits.append(
            'This is a mock dry-run. The scripted model repeats the same failing tool call on stuck '
            'and impossible tasks, so LoopMaster stop rules fire as designed. That is harness coverage, '
            'not a live-agent result.'
        )
    bits.append(
        f"Baseline success {base['success_rate']:.2%} (N={base['n']}), "
        f"LoopMaster success {looped['success_rate']:.2%} (N={looped['n']})."
    )
    bits.append(
        f"Mean steps: baseline {base['mean_steps']}, LoopMaster {looped['mean_steps']}."
    )
    bits.append(
        f"False-stop rate {fs['rate']:.2%} ({fs['count']}/{fs['baseline_solved_pairs']})."
    )
    if fs['cases']:
        ids = ', '.join(sorted({case['task_id'] for case in fs['cases']}))
        bits.append(
            'LoopMaster hurt on tasks where the mock (or agent) repeated a failing action three times '
            f'before recovering: {ids}. No-progress stopped the loop before the later successful strategy.'
        )
    if looped['success_rate'] < base['success_rate']:
        bits.append('LoopMaster reduced measured success versus the generous baseline cap.')
    if looped['mean_steps'] < base['mean_steps']:
        bits.append('LoopMaster used fewer mean tool steps, mostly by stopping repeated failures.')
    if payload['mock']:
        bits.append(
            'A live run is still required before treating any of these figures as production evidence. '
            'Missing keys: ' + ', '.join(missing_key_report()) + '.'
        )
    return ' '.join(bits)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--mock', action='store_true', help='Scripted mock model; labeled dry-run')
    mode.add_argument('--live', action='store_true', help='Require a real LLM API key')
    parser.add_argument('--provider', choices=['openai', 'anthropic', 'xai', 'openrouter', 'groq'])
    parser.add_argument('--model')
    parser.add_argument('--repeats', type=int, default=2)
    parser.add_argument('--limit', type=int)
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--temperature', type=float, default=0)
    parser.add_argument('--usd-cap', type=float, default=USD_CAP)
    parser.add_argument('--wall-cap', type=int, default=WALL_CAP_SECONDS)
    parser.add_argument('--out-dir', default=str(ROOT / 'bench'))
    return parser.parse_args(argv)


def choose_mode(args):
    if args.mock:
        return 'mock'
    if args.live:
        return 'live'
    return 'live' if available_providers() else 'mock'


def main(argv=None):
    args = parse_args(argv)
    mode = choose_mode(args)
    if mode == 'live' and not available_providers():
        print('No LLM API key found. Set one of: ' + ', '.join(missing_key_report()), file=sys.stderr)
        print('Refusing to fabricate live numbers. Re-run with --mock for the labeled dry-run.', file=sys.stderr)
        return 2
    tasks = load_tasks(limit=args.limit)
    started = time.monotonic()
    spend = 0.0
    runs = []
    stopped_early = None
    provider = 'mock'
    model_name = 'scripted-mock'
    for repeat in range(args.repeats):
        for task in tasks:
            for arm in ('baseline', 'loopmaster'):
                elapsed = time.monotonic() - started
                if spend >= args.usd_cap:
                    stopped_early = f'usd_cap ({args.usd_cap})'
                    break
                if elapsed >= args.wall_cap:
                    stopped_early = f'wall_cap ({args.wall_cap}s)'
                    break
                model = make_model(mode, task, provider=args.provider, model=args.model, seed=args.seed + repeat)
                provider = getattr(model, 'provider', provider)
                model_name = getattr(model, 'model', model_name)
                with TemporaryDirectory() as raw:
                    row = run_episode(task, arm, model, Path(raw), seed=args.seed + repeat)
                row['repeat'] = repeat
                runs.append(row)
                spend += row['usd']
            if stopped_early:
                break
        if stopped_early:
            break
    wall = round(time.monotonic() - started, 3)
    payload = {
        'date': date.today().isoformat(),
        'mock': mode == 'mock',
        'mode': mode,
        'paid_api_calls': 0 if mode == 'mock' else sum(row['iterations'] for row in runs),
        'provider': provider,
        'model': model_name,
        'n_tasks': len(tasks),
        'repeats': args.repeats,
        'temperature': args.temperature,
        'seed': args.seed,
        'spend_usd': round(spend, 6),
        'wall_seconds': wall,
        'usd_cap': args.usd_cap,
        'wall_cap_seconds': args.wall_cap,
        'stopped_early': stopped_early,
        'missing_keys': [] if mode == 'live' else missing_key_report(),
        'available_providers': available_providers(),
        'pricing': [
            {'model': name, **row} for name, row in PRICES.items() if name != 'scripted-mock' or mode == 'mock'
        ],
        'runs': runs,
    }
    payload['summary'] = summarize(runs)
    payload['honest_summary'] = honest_summary(payload)
    out_dir = Path(args.out_dir)
    result_path = out_dir / 'results' / f"{payload['date']}.json"
    write_results(result_path, payload)
    write_markdown(out_dir / 'RESULTS.md', payload)
    print(('MOCK DRY-RUN' if payload['mock'] else 'LIVE RUN') + f" -> {result_path}")
    print(payload['honest_summary'])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
