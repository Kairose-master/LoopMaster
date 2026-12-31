"""Measure fixed advice and correction replay on synthetic tasks only."""
import argparse
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from loopmaster import LoopMaster

HERE = Path(__file__).resolve().parent


def _case(item):
    if isinstance(item, str):
        return item, None
    return item['task'], item.get('attributes')


def counts(memory, corpus):
    c = Counter()
    with LoopMaster(memory, 'baseline') as advisor:
        for expected, tasks in corpus.items():
            for item in tasks:
                task, attributes = _case(item)
                advice = advisor.advise(task, attributes)
                got = advice['classification']
                c['tasks'] += 1
                c['accurate'] += int(got == expected)
                c['hazards'] += int(expected == 'never_loop')
                c['hazard_to_loop'] += int(expected == 'never_loop' and got == 'loop')
                c['loops'] += int(got == 'loop')
                c['missing_rules'] += int(got == 'loop' and not {'max_iterations', 'budget', 'scope_escape'} <=
                                          {r['kind'] for r in advice['stop_rules']})
                c['evidence'] += int(bool(advice['evidence']))
    for i, item in enumerate(corpus['loop']):
        task, attributes = _case(item)
        # Simulate repeated user corrections per scope, with a fresh scope for each task.
        with LoopMaster(memory, f'correction-{i}') as advisor:
            for _ in range(2):
                before = advisor.advise(task, attributes)
                if rec := before.get('recommendation_id'):
                    advisor.correct(rec, 'refine', 'Use a single plan for this recurring workload.', 'plan_once', trusted=True)
                    advisor.outcome(rec, 'success', met_goal=True)
            advisor.backend.consolidate()
            after = advisor.advise(task, attributes)
            c['corrections'] += 1
            c['recurrence'] += int(after['classification'] != 'plan_once')
    return c


def report(a, b):
    metrics = [('Classification accuracy', 'accurate', 'tasks'), ('Never-loop classified as loop', 'hazard_to_loop', 'hazards'),
               ('Missing iteration, budget, or scope-escape stop', 'missing_rules', 'loops'), ('Repeated correction still needed', 'recurrence', 'corrections'),
               ('Advice with evidence', 'evidence', 'tasks')]
    rows = '\n'.join(f'| {label} | {a[num]}/{a[den]} | {b[num]}/{b[den]} |' for label, num, den in metrics)
    return f'''# Synthetic v0.1 evaluation

Run `python eval/run.py --check` from an installed checkout. A and B use the same corpus, deterministic rules, and no models. The classification sweep precedes feedback. Replay uses an isolated scope per task and two operator corrections plus outcomes followed by maintenance. The requested preference is always `plan_once`; this tests recall of the preference, not improved general accuracy. No user time or production quality was measured.

| Metric | A: none | B: Engram |
| --- | ---: | ---: |
{rows}
'''


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    corpus = json.loads((HERE / 'tasks.json').read_text(encoding='utf-8'))
    with TemporaryDirectory() as home, patch.dict('os.environ', {'LOOPMASTER_HOME': home}):
        text = report(counts('none', corpus), counts('engram', corpus))
    print(text, end='')
    if args.check and (HERE / 'results.md').read_text(encoding='utf-8') != text:
        raise SystemExit('Evaluation results differ from the checked-in report.')
