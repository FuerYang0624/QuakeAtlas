"""Reconcile the publisher issue lists independently of Crossref.

Run manually to rebuild the inventory. Only publish per-issue checksums and
numbers, never wholesale tables of contents, author lists or raw abstracts.
"""
import hashlib
import json
import re
import time
from urllib.parse import urlsplit

from fetch import CONFIG, get, read, write, now
import china
import geodesy as j

PATH = CONFIG / 'publisher-issues.json'


def origin(key):
    if key == 'jggs':
        return j.ARCHIVE
    return china.ISSUES[key][1].rsplit('/', 1)[0] + '/allvolumes'


def checked_dest(key, item):
    address = item['url']
    parts = urlsplit(address)
    if key == 'jggs':
        valid = address == j.BASE + parts.path + '?' + parts.query and j.STAGE.fullmatch(parts.path + '?' + parts.query)
    else:
        path = '/'.join(str(item[k]) for k in ('year', 'volume', 'issue'))
        valid = address == origin(key).rsplit('/', 1)[0] + '/' + path
    if not valid or any(type(item[k]) is not int or item[k] < 1 for k in ('year','volume','issue','records')):
        raise ValueError('Invalid publisher issue')
    return address


def entries(key, data):
    seen = set()
    for item in data['journals'][key]:
        ident = (item['year'], item['volume'], item['issue'])
        url = checked_dest(key, item)
        if ident in seen or url in seen or not re.fullmatch('[a-f0-9]{64}', item['digest']):
            raise ValueError('Ambiguous issue receipt')
        seen.update([ident, url])
        yield item


def historical():
    return [((v['volume'],v['issue']),v['url']) for v in entries('jggs', read(PATH))]


def compact(data):
    out = {}
    for key in ('jggs', *china.CAST):
        items = list(entries(key, data))
        years = sorted(set(v['year'] for v in items))
        if not years or min(years) < 2010 or max(years) > int(data['asOf'][:4]) + 1:
            raise ValueError('Missing issue receipt')
        out[key] = dict(issues=len(items), records=sum(v['records'] for v in items), years=years)
    return out


def sources(key, load):
    body = load(origin(key))
    if key == 'jggs':
        years = {j.ARCHIVE}
        for anchor in china.soup(body).select('a[href*="volume="]'):
            path = anchor['href']
            if re.fullmatch(re.escape(j.SERIES + 'archive?journalId=' + j.ID) + r'&volume=20\d\d&issn=' + j.ISSN,path):
                years.add(j.BASE + path)
        visited = set()
        for url in sorted(years):
            for (vol,no), target in j.issues(body if url == j.ARCHIVE else load(url)):
                if target in visited:continue
                visited.add(target)
                yield None,vol,no,target
    else:
        for (year,vol,no), target in china.cast_archive(body, key):
            yield year,vol,no,target


def audit(load):
    out = {'asOf':now().date().isoformat(), 'journals':{}}
    for key in ('jggs',*china.CAST):
        result = []
        seen = set()
        for year,volume,issue,url in sources(key,load):
            body = load(url)
            if key == 'jggs':
                rows = j.issue(body,(volume,issue))
                dates = set(int(r['date'][:4]) for r in rows)
                if len(dates)!=1:raise ValueError('JGGS dates differ within issue')
                year = dates.pop()
                count = len(china.soup(body).select('.v4-article-list-item .v4-article-title a[href*="/article/"]'))
            else:
                doc = china.soup(body)
                rows = china.cast_issue(doc,key,(year,volume,issue))
                count = len(doc.select('.article-list li .article-l .j-title-1 a[href]'))
            ids = sorted(r['id'] for r in rows)
            if len(set(ids))!=count or seen.intersection(ids):
                raise ValueError(f'Unresolved publisher records {key} {year}/{issue}: {len(ids)} of {count}')
            seen.update(ids)
            result.append(dict(year=year,volume=volume,issue=issue,url=url,records=count,
                          digest=hashlib.sha256('\n'.join(ids).encode()).hexdigest()))
        out['journals'][key] = sorted(result,key=lambda v:(v['year'],v['volume'],v['issue']),reverse=True)
    compact(out)
    return out


if __name__=='__main__':
    def load(url):
        time.sleep(5)
        return get(url,text=True,attempts=2,timeout=25,size=5_000_000)
    result = audit(load)
    print(compact(result))
    write(PATH,json.dumps(result,indent=2,ensure_ascii=False))
