"""Direct tables for JGGS. A Crossref ISSN query alone omits this journal."""
import re
import time
from datetime import datetime
from bs4 import BeautifulSoup
from fetch import get, RateLimited
from metadata import doi, record, text, fold

NAME = 'Journal of Geodesy and Geoinformation Science'
ISSN = '2096-5990'
BASE = 'https://www.sciopen.com'
SERIES = '/journal/join_journal/'
ID = '1696361263807488001'
ARCHIVE = BASE + SERIES + 'archive?journalId=' + ID + '&issn=' + ISSN
STAGE = re.compile(re.escape(SERIES + 'stage_page?stage=5&id=' + ID)
                   + r'&issueIndex=\d{14,22}&issn=' + ISSN)
ARTICLE = re.compile(r'/article/(10\.11947/j\.jggs\.(20\d\d)\.\d{4})', re.I)
RELATED = re.compile(r'earthquake|tsunami|seismic|tectonic|volcan|plate movement|fault slip|crustal|'
                     r'InSAR|deformation|land subsidence|ground displacement|geodetic|gravity change', re.I)


def issues(body):
    table = BeautifulSoup(body, 'html.parser')
    links = {}
    for node in table.select('.archive-no a[href]'):
        v = re.fullmatch(r'Volume\s+(\d+),\s*Issue\s+(\d+)', node.get_text(strip=True), re.I)
        if v and STAGE.fullmatch(node['href']):
            item = (int(v[1]), int(v[2]))
            if links.setdefault(item, node['href']) != node['href']:
                raise ValueError('Ambiguous JGGS issue')
    if not links:
        raise ValueError('Unrecognized JGGS archive')
    return [(k, BASE + links[k]) for k in sorted(links, reverse=True)]


def issue(body, expected):
    table = BeautifulSoup(body, 'html.parser')
    found = {}
    for card in table.select('.v4-article-list-item'):
        a = card.select_one('.v4-article-title a[href]')
        names = card.select_one('.v4-article-author')
        pub = card.select_one('.v-article-publish-time')
        match = a and ARTICLE.fullmatch(a['href'].strip())
        if not match or not names or not pub:
            continue
        cite = re.search(r'Published:\s*(\d{1,2}\s+[a-zA-Z]+\s+(20\d\d))\s*\2,\s*(\d+)\((\d+)\)',
                         pub.get_text(' ', strip=True))
        if not cite or (int(cite[3]), int(cite[4])) != expected or cite[2] != match[2]:
            continue
        title = text(a.get_text(' ', strip=True), 850, title=True)
        for button in names.select('.show-auth-more-btn'):
            button.decompose()
        authors = [v.strip() for v in names.get_text(' ', strip=True).split(',') if v.strip()]
        if not authors or any('@' in x or len(x) > 130 for x in authors):
            continue
        day = datetime.strptime(cite[1], '%d %B %Y').date().isoformat()
        row = record('期刊官网', doi(match[1]), 'article', title, authors, NAME, day,
                     'published', url=BASE + match[0])
        if row and found.setdefault(row['id'], row)['title'] != row['title']:
            raise ValueError('Conflicting JGGS titles')
    if not found:
        raise ValueError('Unrecognized JGGS issue')
    return list(found.values())


def detail(row, body):
    page = BeautifulSoup(body, 'html.parser')
    def values(name):
        return [text(n['content']) for n in page.select(f'meta[name="citation_{name}"][content]')]
    def one(name):
        result = values(name)
        if len(result) != 1:
            raise ValueError('Missing or ambiguous JGGS citation')
        return result[0]
    if (doi(one('doi')) != row['id'] or one('issn') != ISSN or one('journal_title') != NAME
            or fold(one('title')) != fold(row['title'])
            or datetime.strptime(one('publication_date'), '%Y/%m/%d').date().isoformat() != row['date']):
        raise ValueError('JGGS citation does not match the issue')
    abstract = page.select('.v4-art-abstract')
    if len(abstract) != 1:
        return row
    body = ' '.join(p.get_text('', strip=False).strip() for p in abstract[0].select('p'))
    if len(body) < 100 or re.search(r'@|https?://', body):
        return row
    return record('期刊官网', row['id'], 'article', row['title'], values('author') or row['authors'],
                  NAME, row['date'], 'published', body, url=row['url']) or row


def monitor(probe, deep, known):
    # Read the newest issue every pass. Rotate the other listed issues in
    # deeper checks, including late additions to earlier volumes.
    batch = issues(get(ARCHIVE, text=True, timeout=22, attempts=2, size=3_500_000))
    if deep:
        from publisher_issues import historical
        listed = {v for v,_ in batch}
        batch += [(v,link) for v,link in historical() if v not in listed]
    selected = batch[:1]
    if deep and len(batch) > 1:
        selected += list(probe.batches(batch[1:], 1, lambda pair: pair[1]))
    rows = {}
    for volume, dest in selected:
        time.sleep(5)
        try:
            papers = issue(get(dest, text=True, timeout=24, attempts=2, size=4_500_000), volume)
        except RateLimited:
            if rows:probe.accept(list(rows.values()))
            raise
        except (OSError, ValueError) as exc:
            probe.issue(exc)
            continue
        rows.update({p['id']:p for p in papers})
    if not rows:
        return
    todo = [r for r in rows.values() if RELATED.search(r['title'])
            and not known.get(r['id'], {}).get('abstractAvailable')]
    # Never let a missing detail page discard verified table-of-contents data.
    for row in sorted(todo, key=lambda p: p['id'] in known)[:4]:
        try:
            time.sleep(5)
            rows[row['id']] = detail(row, get(row['url'], text=True, timeout=20, attempts=1, size=3_500_000))
        except Exception as exc:
            probe.issue(exc)
            if not isinstance(exc, ValueError):
                break
    probe.accept(list(rows.values()))
