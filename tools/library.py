"""Build an immutable-ID local research library. Network refreshes are additive."""
from __future__ import annotations
from intake import *
from notes import note_path
from china import ISSUES, toc
from catalogue import Pool,snapshot
from collections import defaultdict
def files(folder=DATA):
    return {p['id']:p for f in sorted((folder/'works').glob('*.jsonl')) for p in jsonlines(f)}
def public(p):
    """Keep a reviewed allow-list. The raw abstract never leaves the job."""
    whitelist=('id','kind','title','authors','authorCount','journal','date','basis','registered','updated','url',
               'sources','events','proof','tags','related','translation','model','zh','en','added','abstractAvailable')
    return {k:p[k]for k in whitelist if k in p}
def commit_works(items,day=None,folder=DATA):
    buckets=defaultdict(list)
    for key in sorted(items):
        p=items[key]
        p.setdefault('added',day or now().date().isoformat())
        if p.get('_abstract'):p['abstractAvailable']=True
        if p.get('model') not in ('整理','题录'):
            note=read(note_path(p),{})
            if note.get('k')==key:p.update(note['result'])
        buckets[hashlib.sha256(key.encode()).hexdigest()[:1]].append(public(p))
    for name,rows in buckets.items():save(folder/'works'/(name+'.jsonl'),rows)
def pinned(items,ix):
    for x in read(CONFIG/'selected.json',[]):
        x=x.copy();x['events']=[ix.bykey[k]for k in x.pop('attach')]
        x['proof']=['震例核对']*len(x['events'])
        x['_pinned']=True
        old=items.get(x['id'],{})
        q={**old,**x}
        q['sources']=sorted(set(old.get('sources',[])+x['sources']))
        if x['model']=='题录' and old.get('zh'):
            for n in ('zh','en','model'):q[n]=old[n]
        items[q['id']]=q
    for key in read(CONFIG/'exclude.json',{}):items.pop(key,None)
    return items
def journal_rows():
    for k,title in [('whu','whu2'),('dd','ddcurrent'),('dz','dizhen')]:
        src=CACHE/'raw'/title
        if not src.exists():continue
        for p in toc(src.read_text(),k):
            if not p['date']:p.update(date=now().date().isoformat(),basis='seen')
            yield p
    for f in sorted((CACHE/'harvest/journals').glob('*.gz')):
        try:rows=toc(gzip.decompress(f.read_bytes()).decode(),f.name.split('-')[0])
        except (ValueError,EOFError):continue
        for p in rows:
            if p.get('date'):yield p
def rebuild():
    index=Index(list(jsonlines(DATA/'events.jsonl')))
    def rows():
        yield from read_raw(CACHE/'harvest')
        yield from journal_rows()
    works=pinned(collect(rows(),index),index)
    counts=Counter()
    for row in works.values():
        counts.update(row['sources'])
    print('IDs',len(works),'sources',dict(counts))
    save(CACHE/'candidates.jsonl',sorted(works.values(),key=lambda p:p['id']))
    return works
def grouped(works):
    """Preferred record per family; preserve all original names and direct access to versions."""
    combined=[]
    for g in Families(works).groups():
        x=public(g[0]);x['sources']=sorted({s for p in g for s in p['sources']})
        lookup={}
        for p in g:
            for i,why in zip(p['events'],p['proof']):lookup.setdefault(i,why)
        x.update(events=list(lookup),proof=list(lookup.values()),added=min(p['added']for p in g),
                 changed=max(p['added']for p in g))
        if len(g)>1:
            x['versions']=[{k:v for k,v in p.items()if k in ('kind','id','title','journal','date','url','basis','added')}for p in g[1:]]
        combined.append(x)
    return combined
def summary(items):
    v=grouped(items)
    print('Unique',len(v),'notes',sum('zh'in a for a in v),'translated',sum('translation'in a for a in v),'coverage',len({i for a in v for i in a['events']}))
    print(Counter(a['kind']for a in v))
    by=Counter(i for p in v for i in p['events'])
    print('Most',by.most_common(10),'Examples',[(k,by[k])for k in [3387,3417,3310,3145,277,2609,2612]])
    print('China journals',sum('期刊官网'in a['sources']for a in v),'DOI',sum(bool(doi(a['id']))for a in v))
def main():
    if '--rebuild' in sys.argv:items=rebuild()
    else:items={p['id']:p for p in jsonlines(CACHE/'candidates.jsonl')}
    for p in items.values():p.setdefault('added',now().date().isoformat())
    if '--write' in sys.argv:
        old=files()
        if set(old)-set(items) and '--reviewed-snapshot' not in sys.argv:raise SystemExit('Would remove works from a live database.')
        commit_works(items)
    summary(items)
if __name__=='__main__':main()
