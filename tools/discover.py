"""Find smaller earthquakes from published evidence, without inventing catalogue events."""
from __future__ import annotations

import re
from collections import defaultdict
from associate import Index, FOCUS, EXCLUDE, YEAR, dayMatch, explicit_dates, matchesmag, mags, near_year
from catalogue import present, Pool
from metadata import DATA, CONFIG, doi, fold, read

RESERVE = DATA / 'reserve.jsonl'
CALENDAR = re.compile(r'\d{1,2}月\s*\d{1,2}日|\d{4}[./-]\d{1,2}[./-]\d{1,2}|\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[., -]+\d{1,2}\b|\b\d{1,2}(?:th|rd|st|nd)?[ -]+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)',re.I)
SEQUENCE = re.compile(r'earthquakes\b|(?:doub|trip)let|sequence of|twin\s+|两次|双震|多次|震群',re.I)
def eligible(event):
    mag=max(v['m'] for v in event['solutions'].values())
    return (mag>=5.0 or (event['cn'] and mag>=4.0)) and 'noaa' not in event['solutions']

def candidates(pool):
    """Keep only agency solutions, never unverified names or borrowed article metadata."""
    return [e for e in pool.events if not e.get('id') and eligible(e)]

def persist(events):
    return sorted(({'solutions': e['solutions']} for e in events if not e.get('id')),
        key=lambda e:min((v['t'],v['id']) for v in e['solutions'].values()))

def prefilter(rows,known):
    import scope_filter
    excludes=set(read(CONFIG/'exclude.json',{})) | set(read(CONFIG/'mirrors.json',{}))
    for p in rows:
        if not p or p.get('kind')not in ('article','preprint') or p['id'] in known or p['id']in excludes:continue
        if scope_filter.reason(p) in ('health','social','application'):continue
        article_number=re.fullmatch(r'zgdz-(?:20[0-3]\d\d{4,7}|zgdzzwb-\d{2}-\d-\d{1,4})',p['id'])
        original=article_number and p.get('url')=='https://zgdz.ijournals.cn/zgdz/article/abstract/'+p['id'][5:] and '期刊官网' in p.get('sources',[])
        if not doi(p['id']) and not original:continue
        title=p['title']
        if not FOCUS.search(title) or EXCLUDE.search(title) or SEQUENCE.search(title):continue
        years=set(YEAR.findall(title))|{s[:4]for s in explicit_dates(title)};mag=mags(title)
        if len(years)!=1 or len(mag)!=1 or max(mag)>6.6 or min(mag)<4:continue
        y=next(iter(years))
        if not ('2000'<=y<=p['date'][:4]):continue
        yield p,y,mag

def identify(ix,p,year,mag):
    """A publication must be unambiguous among *all* known and candidate earthquakes."""
    title=p['title'];txt=fold(title);exact=explicit_dates(title);full_date=bool(exact or CALENDAR.search(title))
    if not full_date and re.search(r'aftershock|foreshock|余震|前震',title,re.I):return None
    found=set()
    for name in set(ix.candidates(txt)):
        if not near_year(txt,name,int(year)):continue
        for i in ix.byname[name]:
            e=ix.e[i];days=ix.days[i]
            if year!=days[0][:4] or p['date']<days[0][:len(p['date'])]:continue
            if not matchesmag(e,mag):continue
            # A local place and year alone do not resolve a moderate shock
            # within a dense aftershock sequence.
            if not full_date and not e['cn'] and max(v['m']for v in e['solutions'].values())<5.5:continue
            if full_date:
                if not (exact.intersection(days) or dayMatch(title,days)):continue
            else:
                if i not in ix.local[name] and i not in ix.special:continue
                # A loose region and a magnitude alone are insufficient.
                if len(name)<(5 if name.isascii() else 2):continue
                if not any(abs(v['m']-next(iter(mag)))<=.105 for v in e['solutions'].values()):continue
            found.add(i)
    if len(found)!=1:return None
    i=next(iter(found))
    if i>=0:return None
    # An exact paper assignment must survive the main index rules too.
    if set(ix.assign(p))!={i}:return None
    return i

def promote(events,waiting,rows,known):
    """Only the first matching study assigns a public number. Further scans are idempotent."""
    waiting=[e for e in waiting if not e.get('id')]
    if not waiting:return {}
    papers=list(prefilter(rows,known))
    if not papers:return {}
    virtual={-n:e for n,e in enumerate(waiting,1)}
    ix=Index(events+[{**item,'id':n}for n,item in virtual.items()])
    proofs=defaultdict(set)
    for p,year,mag in papers:
        match=identify(ix,p,year,mag)
        if match:proofs[match].add(p['id'])
    current=max((e['id']for e in events),default=0)
    promoted={}
    for n in sorted(proofs,key=lambda a:(virtual[a]['t'],virtual[a]['lon'],a)):
        entry=virtual[n]
        current+=1
        entry.update(id=current,discovered=min(proofs[n]))
        events.append(entry)
        promoted[current]=sorted(proofs[n])
    return promoted

def historical(active,raw,bulletins=()):
    """Reconcile a checked snapshot without replacing live event parameters."""
    seen=Pool(active)
    kept=[]
    for e in raw.events:
        if any((k,v['id']) in seen.ids or seen.closest(v,dt=12,km=35,dm=.65) for k,v in e['solutions'].items()):
            continue
        kept.append({'solutions':e['solutions']})
    pool=Pool(kept)
    for rows in bulletins:
        rows=[v for v in rows if ('cenc',v['id'])not in seen.ids]
        pool.add('cenc',rows)
    result=[]
    for e in pool.events:
        if any(seen.closest(v,dt=12,km=35,dm=.65)for v in e['solutions'].values()):continue
        e.update(present(e['solutions']))
        if eligible(e):result.append(e)
    return result

def complete_sequences(pool, events, waiting, works, origins):
    """Promote a smaller shock only with independent, complete dated evidence.

    One earthquake must already be linked to this article. Require the same DOI
    in each ISC entry, unambiguous agency pairs and a one-to-one UTC date list.
    Never use the article's date, a date span, or an undated shared region.
    """
    import directories, isc_links, scope_filter
    from catalogue import distance
    origins = list(origins)
    rows = [r for r in origins if any(k in works for k in r.get('dois', ()))]
    if not rows:
        return 0
    pending = {id(e) for e in waiting if not e.get('id')}
    blocked = set(read(CONFIG/'associations.json', {})) | set(read(CONFIG/'subject-only.json', {}))
    counts = defaultdict(int)
    for r in rows:
        for k in set(r.get('dois', ())):
            counts[k] += 1
    paired = defaultdict(list)
    for e, r in directories.pairs(pool, origins):
        if not directories.valid('isc', r) or r['t'][:10] != e['t'][:10]:
            continue
        if e.get('isc') and e['isc']['id'] != r['id']:
            continue
        for k in set(r.get('dois', ())):
            if k in works and k not in blocked and 2 <= counts[k] <= 4:
                paired[k].append((e, r))
    linked = {e['id'] for e in events}
    occupied = {e['isc']['id']:e for e in events if e.get('isc')}
    current = max(linked, default=0)
    added = 0
    for k in sorted(paired):
        p = works[k]
        group = sorted(paired[k], key=lambda pair:pair[0]['t'])
        new = [(e,r) for e,r in group if not e.get('id')]
        if (not new or len(group) != counts[k] or p.get('kind') != 'article' or
                not doi(k) or isc_links.NEWS.search(k) or p.get('model') == '整理' or not p.get('events') or
                'ISC 书目 · 日期' not in p.get('proof', ()) or scope_filter.reason(p)):
            continue
        title = p['title']
        if (not SEQUENCE.search(title) or EXCLUDE.search(title) or
                isc_links.NOT_STUDY.search(fold(title)) or mags(title) or
                re.search(r'\b(?:from|between|through|review|catalogue|catalog|comparison with)\b|综述|目录|期间', title, re.I)):
            continue
        dates = explicit_dates(title)
        previous = {e['id'] for e,r in group if e.get('id')}
        if (len(dates) != len(group) or {e['t'][:10] for e,r in group} != dates or
                previous != set(p['events']) or not previous <= linked or
                len({r['id'] for e,r in group}) != len(group) or
                any(occupied.get(r['id'], e) is not e for e,r in group) or
                any(id(e) not in pending or not eligible(e) for e,r in new) or
                any(distance(e,a)>250 for e,r in group for a,_ in group) or
                p['date'] < max(dates)[:len(p['date'])]):
            continue
        for e,r in new:
            current += 1
            e.update(id=current, discovered=k,
                     isc={s:r[s] for s in ('id','t','lat','lon','m','z','type') if r.get(s) is not None})
            events.append(e)
            occupied[r['id']] = e
            linked.add(current)
            added += 1
        works[k] = dict(p, events=[e['id'] for e,r in group],
                        proof=['ISC 书目 · 日期']*len(group), sources=sorted(set(p['sources']) | {'ISC'}))
    return added
