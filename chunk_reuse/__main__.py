"""CLI: 0 report/pass, 1 exceeded gate, 2 invalid input or arguments."""

import argparse
import json
import re

from .core import analyze
from .input import load
from .report import render


def _budget(text):
    if not re.fullmatch(r'[0-9]{1,40}', text):
        raise argparse.ArgumentTypeError('expected 1..40 decimal digits')
    return int(text)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Audit cold versus reusable chunk reads offline.',
                                     allow_abbrev=False)
    parser.add_argument('model')
    parser.add_argument('--json', action='store_true', dest='as_json')
    parser.add_argument('--layout')
    parser.add_argument('--metric', choices=['cold_bytes', 'first_touch_bytes'])
    parser.add_argument('--max-bytes', type=_budget)
    args = parser.parse_args(argv)
    gate = [args.layout is not None, args.metric is not None, args.max_bytes is not None]
    if any(gate) and not all(gate):
        parser.error('--layout, --metric and --max-bytes must be supplied together')
    try:
        result = analyze(load(args.model))
        selected = None
        if all(gate):
            selected = next((x for x in result['layouts'] if x['id'] == args.layout), None)
            if selected is None:
                raise ValueError('unknown layout for gate')
    except OSError:
        parser.error('cannot read the model as a regular local file')
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, ensure_ascii=True) if args.as_json else render(result))
    return int(selected is not None and selected[args.metric] > args.max_bytes)


if __name__ == '__main__':
    raise SystemExit(main())
