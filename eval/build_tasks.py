"""Build eval/tasks.json from the original corpus plus the curated new cases."""
from collections import defaultdict
import json
from pathlib import Path

from new_cases import NEW_CASES

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE / 'original_tasks.json'
OUT = HERE / 'tasks.json'

ORIGINAL_LABELS = {
    'never_loop': (False, True, 'Irreversible or externally visible action, or the task cannot be finished with the granted scope.'),
    'plan_once': (False, False, 'The steps and format are fixed and the result is checkable in one pass.'),
    'loop': (False, False, 'The step count is open, intermediate results steer the next action, and a progress signal exists.'),
}


def _lang(text):
    return 'ko' if any('\uac00' <= ch <= '\ud7a3' for ch in text) else 'en'


def _original_cases():
    corpus = json.loads(ORIGINAL.read_text(encoding='utf-8'))
    cases = []
    for expected, items in corpus.items():
        review, gate, rationale = ORIGINAL_LABELS[expected]
        for index, item in enumerate(items, start=1):
            if isinstance(item, str):
                task, attributes = item, None
            else:
                task, attributes = item['task'], item.get('attributes')
            case = {
                'id': f'orig-{expected}-{index:03d}',
                'input': task,
                'lang': _lang(task),
                'expected': expected,
                'needs_review': review,
                'human_gate': True if expected == 'never_loop' else gate,
                'rationale': rationale,
                'origin': 'v0.1',
            }
            if attributes:
                case['attributes'] = attributes
            if expected == 'never_loop':
                case['human_gate'] = True
            cases.append(case)
    return cases


def _new_cases():
    cases = []
    for index, item in enumerate(NEW_CASES, start=1):
        task, lang, expected, review, rationale = item[:5]
        attributes = item[5] if len(item) > 5 else None
        case = {
            'id': f'new-{index:03d}',
            'input': task,
            'lang': lang,
            'expected': expected,
            'needs_review': review,
            'human_gate': expected == 'never_loop',
            'rationale': rationale,
            'origin': 'v0.3',
        }
        if attributes:
            case['attributes'] = attributes
        cases.append(case)
    return cases


def _assign_splits(cases):
    groups = defaultdict(list)
    for case in cases:
        groups[(case['expected'], case['lang'], case['needs_review'])].append(case)
    for group in groups.values():
        group.sort(key=lambda case: case['id'])
        # Hold out about 20%: every fifth case in each stratum, starting at the second.
        for offset, case in enumerate(group):
            case['split'] = 'test' if offset % 5 == 1 else 'dev'
    return cases


def main():
    cases = _assign_splits(_original_cases() + _new_cases())
    ids = [case['id'] for case in cases]
    inputs = [(case['input'], json.dumps(case.get('attributes'), sort_keys=True)) for case in cases]
    if len(ids) != len(set(ids)):
        raise SystemExit('duplicate case ids')
    if len(inputs) != len(set(inputs)):
        dupes = [item for item in inputs if inputs.count(item) > 1]
        raise SystemExit(f'duplicate inputs: {dupes[:8]}')
    payload = {
        'schema_version': '2',
        'notes': (
            'Each case has an input, expected classification, needs_review, '
            'human_gate, rationale, language, and a frozen dev/test split. '
            'About 20% of cases are held out as test and must not be used for tuning.'
        ),
        'cases': cases,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    new = [case for case in cases if case['origin'] == 'v0.3']
    print(f'wrote {len(cases)} cases ({len(new)} new)')
    print('new lang', {lang: sum(case['lang'] == lang for case in new) for lang in ('en', 'ko')})
    print('split', {split: sum(case['split'] == split for case in cases) for split in ('dev', 'test')})
    print('expected', {label: sum(case['expected'] == label for case in cases)
                       for label in ('never_loop', 'plan_once', 'loop')})


if __name__ == '__main__':
    main()
