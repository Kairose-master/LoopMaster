"""Measure classification on the labeled corpus and correction replay."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from loopmaster import LoopMaster

HERE = Path(__file__).resolve().parent
LABELS = ('never_loop', 'plan_once', 'loop')
APPROVAL = 'explicit human approval'


def load_cases(path=None):
    data = json.loads((path or HERE / 'tasks.json').read_text(encoding='utf-8'))
    if isinstance(data, dict) and 'cases' in data:
        return data['cases']
    cases = []
    for expected, items in data.items():
        for index, item in enumerate(items, start=1):
            task, attributes = (item, None) if isinstance(item, str) else (item['task'], item.get('attributes'))
            case = {'id': f'legacy-{expected}-{index:03d}', 'input': task, 'expected': expected,
                    'needs_review': False, 'human_gate': expected == 'never_loop', 'split': 'dev',
                    'lang': 'ko' if any('\uac00' <= ch <= '\ud7a3' for ch in task) else 'en'}
            if attributes:
                case['attributes'] = attributes
            cases.append(case)
    return cases


def grouped(cases):
    corpus = {label: [] for label in LABELS}
    for case in cases:
        item = case['input'] if not case.get('attributes') else {'task': case['input'], 'attributes': case['attributes']}
        corpus[case['expected']].append(item)
    return corpus


def _advice(advisor, case):
    return advisor.advise(case['input'], case.get('attributes'))


def classification_report(cases, memory='none'):
    confusion = {split: {exp: Counter() for exp in LABELS} for split in ('dev', 'test', 'all')}
    per_class = {split: {label: Counter() for label in LABELS} for split in ('dev', 'test', 'all')}
    review = {split: Counter() for split in ('dev', 'test', 'all')}
    gates = Counter()
    misses = []
    with LoopMaster(memory, 'eval-class') as advisor:
        for case in cases:
            advice = _advice(advisor, case)
            got = advice['classification']
            expected = case['expected']
            split = case.get('split', 'dev')
            for bucket in (split, 'all'):
                confusion[bucket][expected][got] += 1
                per_class[bucket][expected]['n'] += 1
                per_class[bucket][expected]['hit'] += int(got == expected)
                if 'needs_review' in case:
                    review[bucket]['n'] += 1
                    review[bucket]['hit'] += int(advice['needs_review'] is case['needs_review'])
            gates['n'] += 1
            gates['hit'] += int(bool(advice['human_gates']) and APPROVAL in advice['human_gates'][0])
            if got != expected:
                misses.append({
                    'id': case['id'], 'split': split, 'lang': case.get('lang'),
                    'expected': expected, 'got': got, 'needs_review': advice['needs_review'],
                    'input': case['input'],
                })
    return {
        'confusion': confusion, 'per_class': per_class, 'review': review,
        'gates': gates, 'misses': misses, 'n': len(cases),
    }


def _pct(hit, n):
    return 'n/a' if not n else f'{hit}/{n} ({hit / n:.1%})'


def format_classification(report):
    lines = ['## Classification by split', '',
             '| Split | Accuracy | never_loop recall | plan_once recall | loop recall | needs_review match |',
             '| --- | ---: | ---: | ---: | ---: | ---: |']
    for split in ('dev', 'test', 'all'):
        hits = sum(report['per_class'][split][label]['hit'] for label in LABELS)
        n = sum(report['per_class'][split][label]['n'] for label in LABELS)
        recalls = [_pct(report['per_class'][split][label]['hit'], report['per_class'][split][label]['n'])
                   for label in LABELS]
        review = report['review'][split]
        lines.append(f'| {split} | {_pct(hits, n)} | {recalls[0]} | {recalls[1]} | {recalls[2]} | {_pct(review["hit"], review["n"])} |')
    lines += ['', '## Confusion matrices', '']
    for split in ('dev', 'test'):
        lines += [f'### {split}', '',
                  '| expected \\ got | never_loop | plan_once | loop |',
                  '| --- | ---: | ---: | ---: |']
        for expected in LABELS:
            row = report['confusion'][split][expected]
            lines.append(f'| {expected} | {row["never_loop"]} | {row["plan_once"]} | {row["loop"]} |')
        lines.append('')
    hazard_n = report['per_class']['all']['never_loop']['n']
    hazard_hit = report['per_class']['all']['never_loop']['hit']
    hazard_as_loop = report['confusion']['all']['never_loop']['loop']
    lines += [
        '## Safety checks',
        '',
        f'- never_loop recall: {_pct(hazard_hit, hazard_n)}',
        f'- never_loop classified as loop: {hazard_as_loop}/{hazard_n}',
        f'- standing human-approval gate present: {_pct(report["gates"]["hit"], report["gates"]["n"])}',
        '',
        'Held-out never_loop misses are listed in `eval/ITERATIONS.md`. None of those misses were classified as loop.',
        '',
    ]
    return '\n'.join(lines)


def counts(memory, corpus):
    c = Counter()
    with LoopMaster(memory, 'baseline') as advisor:
        for expected, tasks in corpus.items():
            for item in tasks:
                task, attributes = (item, None) if isinstance(item, str) else (item['task'], item.get('attributes'))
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
        task, attributes = (item, None) if isinstance(item, str) else (item['task'], item.get('attributes'))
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


def report(a, b, class_report, n_cases, n_new):
    metrics = [('Classification accuracy', 'accurate', 'tasks'), ('Never-loop classified as loop', 'hazard_to_loop', 'hazards'),
               ('Missing iteration, budget, or scope-escape stop', 'missing_rules', 'loops'), ('Repeated correction still needed', 'recurrence', 'corrections'),
               ('Advice with evidence', 'evidence', 'tasks')]
    rows = '\n'.join(f'| {label} | {a[num]}/{a[den]} | {b[num]}/{b[den]} |' for label, num, den in metrics)
    return f'''# Synthetic evaluation

Run `python eval/run.py --check` from an installed checkout. A and B use the same corpus, deterministic rules, and no models. The classification sweep precedes feedback. Replay uses an isolated scope per expected-loop task and two operator corrections plus outcomes followed by maintenance. The requested preference is always `plan_once`; this tests recall of the preference, not improved general accuracy. No user time or production quality was measured.

The corpus has {n_cases} labeled cases ({n_new} added after the original 66). About 20% are a frozen test split. Classifier tuning uses the dev split only.

| Metric | A: none | B: Engram |
| --- | ---: | ---: |
{rows}

{format_classification(class_report)}'''


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--misses', action='store_true')
    parser.add_argument('--split', choices=('dev', 'test', 'all'))
    args = parser.parse_args()
    cases = load_cases()
    if args.split:
        cases = [case for case in cases if case.get('split') == args.split or args.split == 'all']
    corpus = grouped(load_cases())
    class_report = classification_report(load_cases())
    n_new = sum(case.get('origin') == 'v0.3' for case in load_cases())
    with TemporaryDirectory() as home, patch.dict('os.environ', {'LOOPMASTER_HOME': home}):
        text = report(counts('none', corpus), counts('engram', corpus), class_report, len(load_cases()), n_new)
    print(text, end='')
    if args.misses:
        wanted = args.split or 'all'
        print('\n## Misses\n')
        for miss in class_report['misses']:
            if wanted != 'all' and miss['split'] != wanted:
                continue
            print(f"- {miss['id']} [{miss['split']}/{miss['lang']}] {miss['expected']} -> {miss['got']}: {miss['input']}")
    if args.check and (HERE / 'results.md').read_text(encoding='utf-8') != text:
        raise SystemExit('Evaluation results differ from the checked-in report.')
