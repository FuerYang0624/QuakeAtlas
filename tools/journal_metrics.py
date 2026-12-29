"""Make a small, independent ShowJCR lookup for the journals in QuakeAtlas.

Run from the repository root with Python 3.12. Use --if-needed during an
ingestion to check only changed title lists. Ordinary builds stay offline.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from pathlib import Path
import re
import tempfile
import unicodedata
from urllib.parse import quote
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'site' / 'metrics'
REV = '4687a8f608f20aaf004299992f5d347dba009361'
UPSTREAM = f'https://github.com/hitfyd/ShowJCR/tree/{REV}'
FOLDER = quote('中科院分区表及JCR原始数据文件')
SOURCES = {
    'CAS.csv': ('FQBJCR2025-UTF8.csv', '481224dca2cacc1cce49afb44c968d734c834e498e5ff054f15efb5a548789fc'),
    'JCR.csv': ('JCR2025-UTF8.csv', 'e9a0402f505264a796615bcec697f843af08dbce023ce67164c0f6f4709207c4'),
    'LICENSE': ('LICENSE', '8ceb4b9ee5adedde47b31e975c1d90c73ad27b6b165a1dcd80c7c545eb65b903'),
}
# Explicitly distinguish translated editions and similarly named journals.
# Use ISSNs from the local watchlist where possible. Never inherit a rating by
# substring, a shared prefix, or an unqualified English translation.
CSB_ZH = '科学通报 · Chinese Science Bulletin'
CSB_OLD = 'Chinese Science Bulletin (English edition)'
IDENTITIES = {
    CSB_ZH: '0023-074X',
    # Crossref e.g. 10.1360/sste-2024-0053 and 10.3799/dqkx.2025.074
    'SCIENTIA SINICA Terrae': '1674-7240',
    'Earth Science-Journal of China University of Geosciences': '1000-2383',
    CSB_OLD: '1001-6538',
    # Restrict the Chinese-language editions even if a discovery watchlist
    # also covers translations. The two editions need not share indicators.
    '地球物理学报 · Chinese Journal of Geophysics': '0001-5733',
    '地球物理学报': '0001-5733',
    '地震学报': '0253-3782',
    '中国地震': '1001-4683',  # https://zgdz.ijournals.cn/
    '地震工程学报': '1000-0844',  # tools/china.py, HEP
    '世界地震工程': '1007-6069',
    'Applied Sciences': '2076-3417',
    'Geofísica Internacional': '0016-7169',
}
ISSN = re.compile(r'\b\d{4}-\d{3}[\dX]\b')


def key(value):
    name = unicodedata.normalize('NFKC', value).lower().replace('&', ' and ')
    return re.sub(r'[\s\u2010-\u2015.,:;/()_\-]+', ' ', name).strip()


def display_journal(work):
    """Separate the two journals that Crossref calls Chinese Science Bulletin.

    Constrain the rule to verified DOI series *and* printed titles. The bare
    name alone is ambiguous. Examples of the separate print ISSNs:
    https://api.crossref.org/works/10.1360/csb-2026-1675  (0023-074X)
    https://api.crossref.org/works/10.1007/s11434-013-5998-5  (1001-6538)
    """
    name = work.get('journal', '')
    if work['kind'] != 'article' or name not in (
            'Chinese Science Bulletin', 'Chinese Science Bulletin (Chinese Version)'):
        return name
    doi = work.get('id', '').lower()
    if re.fullmatch(r'10\.1360/(?:csb-?|tb-|n?97)\d{4}(?:-\d+)+', doi):
        return CSB_ZH
    if name == 'Chinese Science Bulletin' and re.fullmatch(r'10\.1007/s11434-01[0-4]-\d+-[0-9a-z]', doi):
        return CSB_OLD
    return name


def files(directory):
    directory.mkdir(exist_ok=True, parents=True)
    result = {}
    for local, (filename, expected) in SOURCES.items():
        target = directory / local
        if target.is_file():
            content = target.read_bytes()
        else:
            path = (FOLDER + '/' if local.endswith('.csv') else '') + filename
            with urlopen(f'https://raw.githubusercontent.com/hitfyd/ShowJCR/{REV}/{path}', timeout=45) as response:
                content = response.read(10_000_000)
        if hashlib.sha256(content).hexdigest() != expected:
            raise ValueError(f'Unexpected bytes in {target}. Review the upstream edition first.')
        if not target.is_file():
            target.write_bytes(content)
        result[local] = content.decode('utf-8-sig')
    return result


class Index:
    def __init__(self, rows, columns):
        self.titles, self.numbers = defaultdict(set), defaultdict(set)
        self.rows = {}
        for row in rows:
            title = key(row['Journal'])
            codes = frozenset(ISSN.findall(' '.join(row[k] for k in columns)))
            identity = (title, codes)
            self.titles[title].add(identity)
            for code in codes:
                self.numbers[code].add(identity)
            self.rows[identity] = row

    def find(self, title, issn):
        candidates = set().union(*(self.numbers[code] for code in issn)) if issn else self.titles[title]
        if len(candidates) == 1:
            identity = next(iter(candidates))
            return self.rows[identity], identity[1]
        return None, frozenset()


def lookup(name, numbers, cas, jcr):
    # If only one table matched the preferred name, look up the other by ISSN.
    c, ci = cas.find(name, numbers)
    j, ji = jcr.find(name, numbers)
    if ci and ji and ci.isdisjoint(ji):
        return None
    if not c and ji:
        c, ci = cas.find(name, ji)
    if not j and ci:
        j, ji = jcr.find(name, ci)
    if not (ci or ji):
        return None
    row = {'issn': sorted(ci | ji)}
    if c and c['年份'] == '2025' and re.match('^[1-4]\\b', c['大类分区']):
        row['cas'] = int(c['大类分区'][0])
        row['area'] = c['大类']
    if j:
        jif = j['IF(2025)'].strip()
        if jif == '<0.1' or re.fullmatch(r'\d+(?:\.\d+)?', jif):
            row['if'] = jif
        quartiles = {}
        for i in range(1, 7):
            category = j[f'Category_{i}'].strip()
            quartile = j[f'IF Quartile(2025)_{i}'].strip()
            if category and re.fullmatch('Q[1-4]', quartile):
                quartiles[category] = int(quartile[1])
        if quartiles:
            row['jcr'] = dict(sorted(quartiles.items(), key=lambda p: (p[1], p[0])))
    return row if len(row) > 1 else None


def inventory():
    known = {}
    for line in (ROOT / 'config/journals.tsv').read_text().splitlines():
        if line and not line.startswith('#'):
            title, codes = line.split('\t')
            known[key(title)] = set(ISSN.findall(codes))
    known.update({key(k): {v} for k, v in IDENTITIES.items()})
    journals = Counter()
    for path in sorted((ROOT / 'data/works').glob('*.jsonl')):
        for line in path.read_text().splitlines():
            work = json.loads(line)
            if work['kind'] == 'article' and work.get('journal'):
                journals[key(display_journal(work))] += 1
    return known, journals


def catalogue_key(known, journals):
    # Counts, dates, authors and article titles do not influence a title match.
    # A previously unlisted title also counts as checked, preventing repeat
    # requests on every run for journals outside the two reference tables.
    labels = [REV, sorted(journals), sorted((k, sorted(v)) for k, v in known.items())]
    packed = json.dumps(labels, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(packed.encode()).hexdigest()[:20]


def write_complete(target, text):
    # Replace only after validation and a complete local write. A timeout in
    # the optional upstream check cannot truncate a working website snapshot.
    with tempfile.NamedTemporaryFile('w', dir=target.parent, encoding='utf-8',
                                     prefix='.journal-', delete=False) as temporary:
        temporary.write(text)
    tmp = Path(temporary.name)
    tmp.chmod(0o644)
    tmp.replace(target)


def generate(directory, if_needed=False):
    known, journals = inventory()
    catalogue = catalogue_key(known, journals)
    target = DEST / 'journals.json'
    if if_needed and target.is_file():
        current = json.loads(target.read_text(encoding='utf-8'))
        if current.get('catalogue') == catalogue and current.get('source') == UPSTREAM:
            print('Journal list unchanged. Using the checked local indicators.')
            return False
    raw = files(directory)
    cas = Index(csv.DictReader(io.StringIO(raw['CAS.csv'])), ['ISSN/EISSN'])
    jcr = Index(csv.DictReader(io.StringIO(raw['JCR.csv'])), ['ISSN', 'EISSN'])
    rows = {}
    for name in sorted(journals.keys() | known.keys()):
        match = lookup(name, known.get(name), cas, jcr)
        if match:
            rows[name] = match
    if not rows.get('geophysical research letters', {}).get('jcr'):
        raise ValueError('Check input schema')
    # Keep single, verified identifiers searchable even outside the metric tables.
    serials = {k: sorted(v) for k, v in sorted(known.items()) if len(v) == 1 and k not in rows}
    result = dict(source=UPSTREAM, catalogue=catalogue, license='GPL-3.0', casYear=2025, jcrYear=2025, serials=serials, journals=rows)
    DEST.mkdir(exist_ok=True, parents=True)
    licence = DEST / 'LICENSE.txt'
    if if_needed and (not licence.is_file() or licence.read_text(encoding='utf-8') != raw['LICENSE']):
        raise ValueError('Review the source licence before changing the checked edition.')
    if not if_needed:
        write_complete(licence, raw['LICENSE'])
    # Keep one line per journal for reviewable updates.
    body = json.dumps(result, ensure_ascii=False, separators=(',', ':')).replace('},"', '},\n"')
    write_complete(target, body + '\n')
    print('Matched lookup keys', len(rows), 'checked raw article titles', len(journals))
    return True


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=ROOT / '.cache' / 'showjcr' / REV)
    parser.add_argument('--if-needed', action='store_true',
                        help='Skip all remote access when the title list and pinned edition match.')
    options = parser.parse_args()
    generate(options.cache, options.if_needed)
