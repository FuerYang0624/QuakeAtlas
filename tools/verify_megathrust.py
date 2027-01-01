"""Verify archived Ye et al. (2016) sample associations against local ComCat IDs.

Pass the unedited output of pdftotext -layout on the first supplement to
10.1002/2015JB012426. See docs/origin.md. No network or writes.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
from catalogue import distance, jsonlines
from fetch import asdate, CONFIG, DATA, read

STUDIES = ('10.1002/2015jb012426', '10.1002/2015jb012427')
TABLES = [('S1', [8], 18), ('S2', range(11, 15), 96)]


def identify(solutions, stamp, lat, lon, magnitude):
    origin = asdate(stamp)
    matches = [s for s in solutions if abs((asdate(s['t']) - origin).total_seconds()) <= 90
               and distance(s, {'lat': lat, 'lon': lon}) <= 120
               and abs(s['m'] - magnitude) <= .32]
    if len(matches) != 1:
        raise ValueError(f'{stamp}: expected one origin, found {len(matches)}')
    return matches[0]['id']


def samples(text, events):
    pages = text.split('\f')
    solutions = [e['solutions']['usgs'] for e in events if 'usgs' in e['solutions']]
    result = {}
    for table, indices, expected in TABLES:
        rank = 0
        for n in indices:
            for line in pages[n - 1].split('\n'):
                line = re.sub('[‐–−]', '-', line.replace('\u00ad', '')).strip()
                if not re.match(r'^(?:19|20)\d{2}-', line):
                    continue
                rank += 1
                if line < '2000':
                    continue
                row = re.sub('-+', '-', line).split()
                key = identify(solutions, row[0] + 'T' + row[1] + ':00Z',
                               float(row[3]), float(row[4]), float(row[6]))
                if key in result:
                    raise ValueError(f'Repeated sample at {table} row {rank}')
                result[key] = f'补充表 {table} · 样本 {rank}'
        if rank != expected:
            raise ValueError(f'{table}: expected {expected} data rows, found {rank}')
    if len(result) != 69:
        raise ValueError(f'Expected 69 samples from 2000 on, found {len(result)}')
    return result


def verify(expected):
    readings = read(CONFIG / 'readings.json')
    links = read(CONFIG / 'associations.json')
    for doi in STUDIES:
        if readings[doi]['roles'] != expected or links[doi] != list(expected):
            raise ValueError('Links or row numbers differ for ' + doi)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('text', type=Path)
    rows = samples(ap.parse_args().text.read_bytes().decode('utf-8'), jsonlines(DATA / 'events.jsonl'))
    verify(rows)
    print(f'Verified {len(rows)} samples per study, preserving original table numbering.')
