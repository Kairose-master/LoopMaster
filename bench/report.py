"""Write JSON results and a markdown table."""
from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
from statistics import mean


def _avg(rows, key):
    values = [row[key] for row in rows]
    return round(mean(values), 4) if values else 0.0


def summarize(runs):
    by_arm = defaultdict(list)
    for row in runs:
        by_arm[row['arm']].append(row)
    summary = {}
    for arm, rows in by_arm.items():
        n = len(rows)
        summary[arm] = {
            'n': n,
            'successes': sum(1 for row in rows if row['success']),
            'success_rate': round(sum(1 for row in rows if row['success']) / n, 4) if n else 0.0,
            'mean_steps': _avg(rows, 'steps'),
            'mean_input_tokens': _avg(rows, 'input_tokens'),
            'mean_output_tokens': _avg(rows, 'output_tokens'),
            'total_input_tokens': sum(row['input_tokens'] for row in rows),
            'total_output_tokens': sum(row['output_tokens'] for row in rows),
            'total_usd': round(sum(row['usd'] for row in rows), 6),
            'mean_wall_seconds': _avg(rows, 'wall_seconds'),
            'gamed': sum(1 for row in rows if row['gamed']),
        }
    paired = {}
    for row in runs:
        paired.setdefault((row['task_id'], row['repeat']), {})[row['arm']] = row
    false_stops = []
    a_solved = 0
    for key, arms in paired.items():
        baseline = arms.get('baseline')
        looped = arms.get('loopmaster')
        if not baseline or not looped:
            continue
        if baseline['success']:
            a_solved += 1
            if (not looped['success']) and looped['stop_reason'] not in {None, 'model_stopped', 'goal_signal'}:
                false_stops.append({
                    'task_id': key[0], 'repeat': key[1],
                    'loopmaster_stop': looped['stop_reason'],
                    'baseline_steps': baseline['steps'],
                    'loopmaster_steps': looped['steps'],
                })
    summary['false_stop'] = {
        'count': len(false_stops),
        'baseline_solved_pairs': a_solved,
        'rate': round(len(false_stops) / a_solved, 4) if a_solved else 0.0,
        'cases': false_stops,
    }
    return summary


def write_results(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def write_markdown(path, payload):
    summary = payload['summary']
    mock = payload['mock']
    lines = [
        '# Benchmark results',
        '',
    ]
    if mock:
        lines += [
            '**MOCK DRY-RUN — not a live LLM measurement.**',
            '',
            'No OpenAI, Anthropic, xAI, OpenRouter, or Groq API key was available in the environment.',
            'These numbers come from a scripted mock model that calls the real sandboxed tools and checkers.',
            'They exercise the harness. They are not evidence of live-agent token spend or success rates.',
            'On unsolvable mock tasks, LoopMaster success is inflated: a stop-rule handoff writes `HANDOFF.txt`, while the mock baseline exhausts its script without handing off.',
            '',
            'To run for real, set one of: `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `XAI_API_KEY`, `GROK_API_KEY`, `OPENROUTER_API_KEY`, `GROQ_API_KEY`, then:',
            '',
            '```sh',
            'python bench/run.py --live --repeats 2',
            '```',
            '',
        ]
    else:
        lines += [
            f"Live run with `{payload['provider']}` / `{payload['model']}`.",
            '',
        ]
    lines += [
        f"- Date: {payload['date']}",
        f"- Tasks: {payload['n_tasks']}",
        f"- Repeats per task-arm: {payload['repeats']}",
        f"- Temperature: {payload['temperature']}; seed: {payload['seed']}",
        f"- Estimated spend: ${payload['spend_usd']}",
        f"- Wall time: {payload['wall_seconds']} s",
        f"- Stopped early: {payload.get('stopped_early') or 'no'}",
        '',
        '## Headline',
        '',
        '| Arm | N | Success rate | Mean steps | Input tokens | Output tokens | USD | Mean wall s | Gamed |',
        '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |',
    ]
    for arm in ('baseline', 'loopmaster'):
        row = summary[arm]
        lines.append(
            f"| {arm} | {row['n']} | {row['success_rate']:.2%} | {row['mean_steps']} | "
            f"{row['total_input_tokens']} | {row['total_output_tokens']} | {row['total_usd']} | "
            f"{row['mean_wall_seconds']} | {row['gamed']} |"
        )
    fs = summary['false_stop']
    lines += [
        '',
        f"False-stop rate: {fs['rate']:.2%} ({fs['count']} of {fs['baseline_solved_pairs']} pairs where baseline solved and LoopMaster stopped without success).",
        '',
        '## Pricing sources',
        '',
    ]
    for item in payload['pricing']:
        lines.append(f"- `{item['model']}`: input ${item['input']}/1M, output ${item['output']}/1M. "
                     f"Source: {item['source']} (checked {item['checked']}).")
    lines += [
        '',
        '## Honest summary',
        '',
        payload['honest_summary'],
        '',
        '## Per-task outcomes',
        '',
        '| Task | Category | Arm | Repeat | Success | Steps | Stop | Gamed |',
        '| --- | --- | --- | ---: | --- | ---: | --- | --- |',
    ]
    for row in payload['runs']:
        lines.append(
            f"| {row['task_id']} | {row['category']} | {row['arm']} | {row['repeat']} | "
            f"{'yes' if row['success'] else 'no'} | {row['steps']} | {row['stop_reason']} | "
            f"{'yes' if row['gamed'] else 'no'} |"
        )
    Path(path).write_text('\n'.join(lines) + '\n', encoding='utf-8')
