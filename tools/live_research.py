"""Detect changes between regular sweeps. A signal is never admission evidence."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import re
import time

import earth_archive
from fetch import get, iso, now, read, write
from datetime import timedelta
from metadata import doi

SERIES = '0094-8276 1944-8007 0012-821X 1385-013X 0027-8424 1091-6490'.split()
TOPIC = re.compile(r'earthquake|seism|tsunami|megathrust|aftershock|foreshock|afterslip|'
                   r'rupture|fault slip|back.?projection|geodesy|geodetic|insar|slow slip|'
                   r'地震|海啸|同震|反投影|震源|破裂', re.I)


def top_journals():
    filters = ','.join('issn:' + s for s in SERIES) + ',type:journal-article'
    page = get('https://api.crossref.org/works',
               {'filter': filters, 'select': 'DOI,title,ISSN', 'rows': 60,
                'sort': 'created', 'order': 'desc'},
               attempts=2, timeout=16, size=600000)
    rows = page['message']['items']
    if not rows:
        raise ValueError('Empty priority index')
    return {doi(row['DOI']) for row in rows if doi(row['DOI']) and
            set(row.get('ISSN', ())).intersection(SERIES) and
            TOPIC.search(' '.join(row.get('title', ())))}


def preprints():
    feed = get(earth_archive.FEED, text=True, attempts=2, timeout=15, size=2000000)
    return {key + '/' + stamp for key, stamp in earth_archive.feed(feed).items()}


def deposits():
    start = (now().date() - timedelta(days=5)).isoformat()
    query = ('titles.title:(earthquake OR tsunami OR coseismic OR aftershock OR megathrust) '
             'AND types.resourceTypeGeneral:(Dataset OR Preprint OR Report OR ConferencePaper) '
             f'AND created:[{start}T00:00:00Z TO *]')
    doc = get('https://api.datacite.org/dois',
              {'query': query,
               'sort': '-created', 'page[size]': 30, 'fields[dois]': 'doi,created,titles'},
              attempts=2, timeout=30, size=600000)
    keys = {doi(row['id']) for row in doc['data'] if row.get('type') == 'dois' and doi(row['id'])}
    if not keys:
        raise ValueError('Empty repository index')
    return keys


def reconcile(previous, batch, stamp):
    state = dict(previous)
    changed = []
    for name, ids in batch.items():
        old = set(previous.get(name, {}).get('ids', ()))
        if name in previous and ids - old:
            changed.append(name)
        # Do not fire for deletions or a reordering of the same search page.
        # Keep a small overlap as feeds sometimes serve an older cached page.
        keep = sorted(ids) + [k for k in previous.get(name, {}).get('ids', ()) if k not in ids]
        state[name] = dict(at=stamp, ids=keep[:180])
    return state, sorted(changed)


def check(home):
    file = home / 'research-feeds.json'
    checks = {'journals': top_journals, 'eartharxiv': preprints, 'datacite': deposits}
    batch = {}
    times = {}
    with ThreadPoolExecutor(max_workers=len(checks)) as workers:
        jobs = {workers.submit(f): k for k, f in checks.items()}
        for task in as_completed(jobs):
            source = jobs[task]
            try:
                batch[source] = task.result()
                times[source] = iso(now())
            except Exception as exc:
                print('Research feed unavailable', source, type(exc).__name__, flush=True)
    state, changed = reconcile(read(file, {}), batch, iso(now()))
    if batch:
        for source, stamp in times.items():
            state[source]['at'] = stamp
        write(file, state)
    print('Research signals', {k: len(v) for k, v in sorted(batch.items())}, 'changed', changed, flush=True)
    return changed


def monitor(home, wake, stop):
    while not stop.is_set():
        start = time.monotonic()
        try:
            if check(home):
                wake.set()
        except Exception as exc:
            print('Research signals skipped', type(exc).__name__, flush=True)
        stop.wait(max(60, 300 - (time.monotonic() - start)))
