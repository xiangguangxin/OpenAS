#!/usr/bin/env python3
"""Compare normalized RTL and model events in one clock domain, independent of row order."""
import argparse
import csv
import json
from pathlib import Path


def read_trace(path):
    events = {}
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = csv.reader(stream, strict=True)
        if next(rows, None) != ['cycle', 'txn', 'event', 'value']:
            raise ValueError(f'{path}: expected cycle,txn,event,value')
        for row in rows:
            if len(row) != 4 or any(not field.strip() for field in row):
                raise ValueError(f'{path}:{rows.line_num}: expected four nonempty fields')
            cycle, txn, event, value = row
            if not (cycle.isascii() and cycle.isdecimal()):
                raise ValueError(f'{path}:{rows.line_num}: invalid cycle')
            key = txn, event
            if key in events:
                raise ValueError(f'{path}:{rows.line_num}: duplicate transaction/event key {key!r}')
            events[key] = {'cycle': int(cycle), 'value': value}
    if not events:
        raise ValueError(f'{path}: no events')
    return events


def compare(rtl, model):
    result = dict(matched=0, missing=0, extra=0, cycle_mismatches=0, value_mismatches=0,
                  first_difference=None)
    earliest = None
    for key in rtl.keys() | model.keys():
        expected, actual = rtl.get(key), model.get(key)
        if expected == actual:
            result['matched'] += 1
            continue
        delta = None
        if expected is None:
            result['extra'] += 1
        elif actual is None:
            result['missing'] += 1
        else:
            delta = actual['cycle'] - expected['cycle']
            result['cycle_mismatches'] += int(delta != 0)
            result['value_mismatches'] += int(actual['value'] != expected['value'])
        order = min(e['cycle'] for e in (expected, actual) if e is not None), key
        if earliest is None or order < earliest:
            earliest = order
            result['first_difference'] = dict(txn=key[0], event=key[1], rtl=expected,
                                              model=actual, delta_cycles=delta)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rtl', type=Path)
    parser.add_argument('model', type=Path)
    args = parser.parse_args()
    try:
        report = compare(read_trace(args.rtl), read_trace(args.model))
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    return int(report['first_difference'] is not None)


if __name__ == '__main__':
    raise SystemExit(main())
