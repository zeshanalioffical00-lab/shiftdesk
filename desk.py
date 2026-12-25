"""Offline triage of fictional alert exports."""
import argparse
import csv
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HEADER = 'id,time,host,user,source,signal'.split(',')
SIGNALS = {'Identity': 'login_anomaly', 'Endpoint': 'endpoint_alert'}


def rows(stream):
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != HEADER:
        raise ValueError('Expected header ' + ','.join(HEADER))
    seen = set()
    for n, fields in enumerate(reader, 2):
        if len(fields) != 6:
            raise ValueError(f'Record {n}: expected six fields')
        key, stamp, host, user, src, signal = fields
        if not all(re.fullmatch(r'[A-Za-z0-9_.-]{1,64}', v) for v in (key, host, user)):
            raise ValueError(f'Record {n}: invalid ID, host or user')
        if key in seen:
            raise ValueError(f'Record {n}: duplicate ID {key}')
        seen.add(key)
        if SIGNALS.get(src) != signal:
            raise ValueError(f'Record {n}: unknown source or mismatched signal')
        fmt = '%Y-%m-%dT%H:%M:%SZ'
        try:
            dt = datetime.strptime(stamp, fmt).replace(tzinfo=timezone.utc)
            if dt.strftime(fmt) != stamp:
                raise ValueError
        except ValueError:
            raise ValueError(f'Record {n}: expected UTC YYYY-MM-DDTHH:MM:SSZ') from None
        yield key, int(dt.timestamp()), host, user, src, signal
    if not seen:
        raise ValueError('Empty alert export')


def queue(stream):
    db = sqlite3.connect(':memory:')
    try:
        db.execute('CREATE TABLE alerts(id TEXT PRIMARY KEY, ts INTEGER, host TEXT, account TEXT, source TEXT, signal TEXT)')
        db.execute('CREATE INDEX lookup ON alerts(host,account,source,ts)')
        db.executemany('INSERT INTO alerts VALUES(?,?,?,?,?,?)', rows(stream))
        groups = {}
        for key, ts, host, user, signal, case in db.execute((ROOT/'queue.sql').read_text()):
            groups.setdefault(case, []).append((ts, key, host, user, signal))
        return sorted(groups.items(), key=lambda x: (len(x[1]) == 1, x[1][0][0], x[0]))
    finally:
        db.close()


def render(cases):
    high = sum(len(events) > 1 for _, events in cases)
    lines = ['# Shift handoff | Fictional data', '',
             f'{len(cases)} cases | {high} escalate | {len(cases)-high} review', '']
    for case, events in cases:
        urgent = len(events) > 1
        action = 'Escalate' if urgent else 'Review'
        host, user = events[0][2:4]
        lines += [f'## {case} | {action} | {host} / {user}', '']
        for ts, key, _, _, signal in events:
            stamp = datetime.fromtimestamp(ts, timezone.utc).isoformat()
            lines.append(f'- {stamp} | {key} | {signal}')
        if urgent:
            delay = events[1][0] - events[0][0]
            note = f'Two sources matched within {delay}s. Send IDs to L2 for sign-in and device verification.'
        else:
            note = 'No qualifying pair. Check neighbouring activity and source coverage before closing.'
        lines += ['', note, '']
    return '\n'.join(lines)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('file', nargs='?', type=Path, default=ROOT/'alerts.csv')
    args = cli.parse_args()
    try:
        with args.file.open(encoding='utf-8-sig', newline='') as stream:
            print(render(queue(stream)), end='')
    except (OSError, ValueError, csv.Error, sqlite3.Error) as err:
        cli.error(str(err))
