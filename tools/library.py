"""Build an immutable-ID local research library. Network refreshes are additive."""
from __future__ import annotations
from intake import *
from notes import note_path,reusable,audit_public_note
from china import ISSUES, toc
from catalogue import Pool,snapshot
from collections import defaultdict
import re
def files(folder=DATA):
    return {p['id']:p for f in sorted((folder/'works').glob('*.jsonl')) for p in jsonlines(f)}
def public(p):
    """Keep a reviewed allow-list. Raw abstracts never enter the public snapshot."""
    whitelist=('id','kind','title','authors','authorCount','organizations','journal','date','basis','registered','updated','url','revision','revisedAt',
               'sources','events','proof','tags','related','translation','model','zh','en','added','indexedAt','publisherTitle','abstractAvailable','mirror','terms','inferred','textKey','scopeSignals','depositType')
    p=byline(p)
    return {k:p[k]for k in whitelist if k in p}
def commit_works(items,day=None,folder=DATA):
    buckets=defaultdict(list)
    titles=read(CONFIG/'titles.json',{})
    for key in sorted(items):
        p=items[key]
        p.setdefault('added',day or now().date().isoformat())
        if p.get('_abstract'):p['abstractAvailable']=True
        if 'terms' not in p:
            p['terms']=terms(p['title'],p.get('_abstract',''))
        if p.get('model')!='整理':
            note=read(note_path(p),{})
            if note.get('k')==key:
                output=reusable(note['result'],p)
                if p.get('translation') and (p.get('publisherTitle') or p.get('model')in (None,'题录')):output.pop('translation',None)
                p.update(output)
        audit_public_note(p)
        if key in titles:apply_title(p,titles[key])
        buckets[hashlib.sha256(key.encode()).hexdigest()[:1]].append(public(p))
    for name,rows in buckets.items():save(folder/'works'/(name+'.jsonl'),rows)
def table_proof(table,events):
    """Entries follow the publication's data rows. The header is never counted."""
    if not re.fullmatch(r'表 [1-9][0-9]*',table) or not events or len(events)!=len(set(events)):
        raise ValueError('Invalid table index or duplicate earthquake in sample list')
    return [f'{table} · 样本行 {i}' for i in range(1,len(events)+1)]

def reading_matches(p,note):
    """A checked reading is for one original title and, when specified, version."""
    return (note.get('sourceTitle',p['title'])==p['title'] and
            note.get('sourceRevision',p.get('revision',0))==p.get('revision',0))

def apply_reading(p,note):
    """A curated caption and its methods stay with the reviewed edition."""
    if not note or not reading_matches(p,note):return False
    if 'tags' in note:
        tags=note['tags']
        if not tags or len(set(tags))!=len(tags) or not set(tags)<=set(RULES):
            raise ValueError('Invalid reviewed methods: '+p['id'])
        p['tags']=list(tags)
    p.update({k:note[k] for k in ('translation','en','zh')},model='整理')
    return True

def approved_title(p,entry):
    """The translation belongs only to the inspected title and version."""
    return (isinstance(entry,dict) and not p.get('publisherTitle') and
            entry.get('sourceTitle')==p['title'] and
            entry.get('sourceRevision')==p.get('revision',0) and
            bool(entry.get('translation','').strip()))

def apply_title(p,entry):
    if approved_title(p,entry):
        p['translation']=entry['translation']
    elif entry and not p.get('publisherTitle') and p.get('translation')==entry.get('translation'):
        p.pop('translation',None)

def pinned(items,ix):
    import ruptures
    # A missing space in the deposited Canterbury title also corrupts
    # searches for “geodetic data” and translated article headings.
    canterbury=items.get('10.1080/00288306.2012.697472')
    if canterbury and 'geodetic dataand observations' in canterbury['title']:
        canterbury['title']=canterbury['title'].replace('geodetic dataand observations','geodetic data and observations')
    samples=list(jsonlines(ruptures.FILE))
    for x in [*read(CONFIG/'selected.json',[]),*ruptures.publications(samples)]:
        x=x.copy();x['events']=[ix.bykey[k]for k in x.pop('attach')]
        if x['id']=='10.17598/nied.0031':
            import regional_models
            # A report without a digital model is only an event-page link.
            # Refresh the DOI's event list after the agency adds a file.
            for entry in read(regional_models.ROOT/'nied.json',[]):
                if not entry.get('file'):continue
                match=regional_models.unique(ix.e.values(),entry,regional_models.matches_japan)
                if match and match not in x['events']:x['events'].append(match)
            x['proof']=['NIED · 数字模型目录']*len(x['events'])
        elif x['id'] in (ruptures.ARTICLE,ruptures.DATASET):
            x['proof']=['补充表 S2 · 样本 '+str(v['sample']) for v in samples]
        elif table:=x.pop('sampleTable',None):x['proof']=table_proof(table,x['events'])
        else:x['proof']=['震例核对']*len(x['events'])
        x['_pinned']=True
        old=items.get(x['id'],{})
        q={**old,**x}
        q['sources']=sorted(set(old.get('sources',[])+x['sources']))
        if x['model']=='题录' and old.get('zh'):
            for n in ('zh','en','model'):q[n]=old[n]
        items[q['id']]=q
    for key,ids in ix.associations.items():
        if key in items and all(ident in ix.bykey for ident in ids):
            items[key].update(events=[ix.bykey[k]for k in ids],proof=['震例核对']*len(ids))
    for key,note in read(CONFIG/'readings.json',{}).items():
        if key not in items:continue
        p=items[key]
        if not apply_reading(p,note):continue
        if detail:=note.get('roles'):
            positions={ix.bykey[ident]:why for ident,why in detail.items()}
            if len(positions)!=len(detail) or set(positions)!=set(p['events']):
                raise ValueError('Event roles do not match curated link set: '+key)
            p['proof']=[positions[i]for i in p['events']]
    for secondary,primary in read(CONFIG/'mirrors.json',{}).items():
        if primary not in items or secondary not in items:continue
        dup=items.pop(secondary)
        if legal_url(dup.get('url','')) and dup.get('url')!=items[primary].get('url'):
            items[primary]['mirror']=dup['url']
    blocked=set(read(CONFIG/'exclude.json',{}))|set(read(DATA/'status.json',{}).get('withdrawn',{}))
    for key in blocked:items.pop(key,None)
    for k,title in read(CONFIG/'titles.json',{}).items():
        if k in items:apply_title(items[k],title)
    for item in items.values():
        if item.get('inferred') in blocked:item.pop('inferred',None)
    from versions import infer_links
    infer_links(items)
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
    from discover import RESERVE
    pool=Pool([*jsonlines(DATA/'events.jsonl'),*(jsonlines(RESERVE) if RESERVE.exists() else [])])
    index=Index(pool.finish(cases()))
    def rows():
        yield from read_raw(CACHE/'harvest')
        yield from journal_rows()
        for f in sorted((CACHE/'harvest'/'journal_details').glob('*.json')):yield read(f)
        yield from rapid.archived(CACHE)
        for f in sorted((CACHE/'harvest'/'fieldnotes').glob('*.json')):yield read(f)
        for f in sorted((CACHE/'harvest'/'eartharxiv').glob('*.json')):yield read(f)
        import usgs_works
        yield from usgs_works.archived(CACHE)
        for f in sorted((CACHE/'harvest'/'copernicus').glob('*.json')):yield read(f)
        for f in sorted((CACHE/'harvest'/'ief').glob('ief-*.json')):yield read(f)
    works=pinned(collect(rows(),index),index)
    counts=Counter()
    for row in works.values():
        counts.update(row['sources'])
    print('IDs',len(works),'sources',dict(counts))
    save(CACHE/'review.jsonl',sorted(index.leads.values(),key=lambda p:p['id']))
    save(CACHE/'candidates.jsonl',sorted(works.values(),key=lambda p:p['id']))
    return works
def grouped(works):
    """Preferred record per family; preserve all original names and direct access to versions."""
    combined=[]
    for g in Families(works).groups():
        x=public(g[0]);x.pop('textKey',None);x['sources']=sorted({s for p in g for s in p['sources']})
        x['terms']=list(dict.fromkeys(t for p in g for t in p.get('terms',[])))
        lookup={}
        for p in g:
            for i,why in zip(p['events'],p['proof']):
                if i not in lookup or lookup[i]=='版本关联':lookup[i]=why
        x.update(events=list(lookup),proof=list(lookup.values()),added=min(p['added']for p in g),
                 changed=max(p['added']for p in g))
        stamps=[p['indexedAt']for p in g if p.get('indexedAt') and p['added']==x['changed']]
        for p in g:
            if not p.get('revisedAt'):continue
            day=asdate(p['revisedAt']).astimezone(BJ).date().isoformat()
            if day>x['changed']:stamps=[];x['changed']=day
            if day==x['changed']:stamps.append(p['revisedAt'])
        if stamps:x['changedAt']=max(stamps)
        if len(g)>1:
            x['versions']=[{k:v for k,v in p.items()if k in ('kind','id','title','journal','date','url','basis','added','revision','inferred')}for p in g[1:]]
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
