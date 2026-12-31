"""Command-line entry point. No task execution is supported."""
import argparse
import json
import sqlite3
import sys

from . import LoopMaster, __version__, core


def _attrs(items):
    result = {}
    for item in items:
        key, equal, val = item.partition('=')
        lowered = val.lower()
        if not equal or key in result:
            raise ValueError('attributes must be unique key=value pairs')
        if key == 'feasible_with_granted_scope':
            if lowered in {'true', 'yes'}:
                result[key] = True
            elif lowered in {'false', 'no'}:
                result[key] = False
            elif lowered == 'unknown':
                result[key] = 'unknown'
            else:
                raise ValueError('feasible_with_granted_scope must be true, false, or unknown')
        elif lowered not in {'true', 'false', 'yes', 'no'}:
            raise ValueError('attributes must be unique key=true or key=false pairs')
        else:
            result[key] = lowered in {'true', 'yes'}
    return result


def _parser():
    parser = argparse.ArgumentParser(prog='loopmaster', description='Advise on loops; never execute tasks.')
    parser.add_argument('--version', action='version', version=__version__)
    parser.add_argument('--memory', help='none, engram, or an installed plugin')
    parser.add_argument('--scope', default='default')
    subs = parser.add_subparsers(dest='command', required=True)
    advise = subs.add_parser('advise')
    advise.add_argument('task')
    advise.add_argument('--framework')
    advise.add_argument('--version')
    advise.add_argument('--attr', action='append', default=[])
    advise.add_argument('--json', action='store_true')
    subs.add_parser('handle').add_argument('--json', action='store_true', required=True)
    defaults = subs.add_parser('defaults')
    defaults.add_argument('framework', nargs='?')
    defaults.add_argument('--version')
    defaults.add_argument('--json', action='store_true')
    outcome = subs.add_parser('outcome')
    outcome.add_argument('--id', required=True)
    outcome.add_argument('--result', choices=['success', 'fail', 'partial'], required=True)
    outcome.add_argument('--human-minutes', type=float)
    outcome.add_argument('--met-goal', choices=['yes', 'no'])
    correct = subs.add_parser('correct')
    correct.add_argument('--id', required=True)
    correct.add_argument('--verdict', choices=['confirm','contradict','refine','retire','reactivate'], required=True)
    correct.add_argument('--note', required=True)
    correct.add_argument('--replacement')
    subs.add_parser('memory').add_argument('operation', choices=['status'])
    review = subs.add_parser('review').add_subparsers(dest='operation', required=True)
    review.add_parser('list')
    for operation in ('approve', 'reject'):
        review.add_parser(operation).add_argument('--id', required=True)
    maintain = subs.add_parser('maintain')
    maintain.add_argument('--dry-run', action='store_true')
    maintain.add_argument('--at')
    subs.add_parser('export-rdf').add_argument('--out', required=True)
    subs.add_parser('validate').add_argument('file')
    subs.add_parser('mcp').add_argument('--transport', choices=['stdio'], default='stdio')
    return parser


def _show_advice(advice):
    print(advice['classification'] + (' (needs review)' if advice['needs_review'] else ''))
    print(advice['reasons'][0])
    if rules := advice['stop_rules']:
        by_kind = {r['kind']: r for r in rules}
        budget = by_kind['budget']
        print(f"Stop: {rules[0]['limit']} iterations / {budget['minutes']} min / {budget['tool_calls']} calls / "
              f"{budget['tokens']} tokens / ${budget['usd']}")
        print(f"Stop on goal, {by_kind['no_progress']['consecutive']} repeats, or "
              f"{by_kind['repeated_error']['consecutive']} repeated errors.")
        print(f"Goal: {by_kind['goal_signal']['signal']} (approved polling exempt from repeats)")
        if default := rules[0].get('framework_default'):
            print(f"Framework default: {default['value']} ({default['setting']}, {default['version']})")
        print('Verify separately: ' + advice['verification_plan'][-1])
        if scope := by_kind.get('scope_escape'):
            print('Stop on scope escape: ' + scope['action'])
    if risks := advice.get('prompt_risks'):
        print('Prompt risk: ' + risks[0])
    print('Gate: ' + advice['human_gates'][0])
    if rec := advice.get('recommendation_id'):
        print('Recommendation ID: ' + rec)
    for warning in advice.get('warnings', []):
        print(warning, file=sys.stderr)


def _run(args, advisor):
    cmd, backend = args.command, advisor.backend
    if cmd == 'advise':
        advice = advisor.advise(args.task, _attrs(args.attr), args.framework, args.version)
        if args.json:
            return advice
        _show_advice(advice)
    elif cmd == 'handle':
        return advisor.handle(json.load(sys.stdin))
    elif cmd == 'outcome':
        return advisor.outcome(args.id, args.result, args.human_minutes,
                               None if args.met_goal is None else args.met_goal == 'yes')
    elif cmd == 'correct':
        return advisor.correct(args.id, args.verdict, args.note, args.replacement, trusted=True)
    elif cmd == 'memory':
        return {**backend.status(), **({'warning': advisor.warning} if advisor.warning else {})}
    elif cmd == 'review':
        return backend.review_queue() if args.operation == 'list' else backend.review(args.id, args.operation)
    elif cmd == 'maintain':
        return backend.consolidate(dry_run=args.dry_run, at=args.at)
    elif cmd == 'export-rdf':
        return backend.export_rdf(args.out)
    elif cmd == 'mcp':
        from .mcp_server import serve
        serve(advisor)


def main(argv=None):
    args = _parser().parse_args(argv)
    try:
        if args.command == 'maintain' and args.dry_run:
            from .memory.registry import resolve_name
            if resolve_name(args.memory) == 'engram':
                from .memory.engram_sqlite import EngramBackend
                print(json.dumps(EngramBackend.preview(args.scope, at=args.at), ensure_ascii=False))
                return 0
        if args.command == 'validate':
            from .memory import validate
            result = validate(args.file)
            print(json.dumps(result, ensure_ascii=False))
            return int(not result['conforms'])
        if args.command == 'defaults':
            rows = core.defaults(args.framework, args.version)
            if args.json:
                print(json.dumps(rows, ensure_ascii=False))
            else:
                print('Framework | Version | Default | Status | Checked | Source')
                for row in rows:
                    print(f"{row['framework']} | {row['version']} | {row['value']} ({row['setting']}) | "
                          f"{'verified' if row['verified'] else 'unverified'} | {row['checked_date']} | {row['source']}")
            return 0
        with LoopMaster(args.memory, args.scope) as advisor:
            result = _run(args, advisor)
        if result is not None:
            print(json.dumps(result, ensure_ascii=False, allow_nan=False))
        return 0
    except (ValueError, TypeError, OSError, RuntimeError, ImportError, sqlite3.Error) as exc:
        print(f'loopmaster: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
