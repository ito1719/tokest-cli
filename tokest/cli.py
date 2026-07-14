'''Command line interface for token estimates.'''

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .estimator import DEFAULT_MODEL, UnknownModelError, estimate_path, summarize, validate_model


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='tokest',
        description='Estimate token counts for text files in one or more paths.',
    )
    parser.add_argument('paths', nargs='+', type=Path, help='file or directory to scan')
    parser.add_argument(
        '--model',
        default=DEFAULT_MODEL,
        help='estimation model: heuristic-v1 or chars',
    )
    parser.add_argument('--json', action='store_true', dest='as_json', help='emit JSON')
    parser.add_argument(
        '--limit',
        type=int,
        default=20,
        help='maximum files to print; 0 prints all',
    )
    parser.add_argument(
        '--min-tokens',
        type=int,
        default=0,
        help='hide files below this token count',
    )
    return parser


def _print_text(model: str, files: list[dict[str, object]], summary: dict[str, object]) -> None:
    print('model: {}'.format(model))
    for item in files:
        print('{:>7}  {}'.format(int(item['tokens']), item['path']))
    print('total: {} tokens across {} files'.format(summary['total_tokens'], summary['file_count']))


def run(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.limit < 0:
        parser.error('--limit must be zero or greater')
    if args.min_tokens < 0:
        parser.error('--min-tokens must be zero or greater')
    try:
        model = validate_model(args.model)
    except UnknownModelError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    missing = [path for path in args.paths if not path.exists()]
    if missing:
        for path in missing:
            print('missing path: {}'.format(path), file=sys.stderr)
        return 2
    estimates: list[dict[str, object]] = []
    for path in args.paths:
        estimates.extend(estimate_path(path, model))
    filtered = [item for item in estimates if int(item['tokens']) >= args.min_tokens]
    filtered.sort(key=lambda item: (-int(item['tokens']), str(item['path'])))
    if args.limit:
        shown = filtered[: args.limit]
    else:
        shown = filtered
    summary = summarize(estimates)
    if args.as_json:
        payload = {
            'model': model,
            'summary': summary,
            'files': shown,
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        _print_text(model, shown, summary)
        if len(shown) < len(filtered):
            print('showing {} of {} files'.format(len(shown), len(filtered)))
    return 0


def main(argv: list[str] | None = None) -> int:
    return run(argv)


if __name__ == '__main__':
    raise SystemExit(main())
