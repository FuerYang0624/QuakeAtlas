"""Reconcile monitored serial catalogues, without publishing raw abstracts.

The rolling job in update.py is independent of this bounded historical audit.
Whole journal-years are certified only by an exact count, never by a topical query.
python tools/catalogue_audit.py --cache .cache/journal-years --through 2026 --publish
Use --fetch GROUP to retrieve or resume one of the named ISSN groups.
"""
from __future__ import annotations
import argparse,gzip,json,hashlib,time
from collections import Counter,defaultdict
from functools import lru_cache
from pathlib import Path
from fetch import CACHE,CONFIG,read,write,asdate,now
from metadata import doi,serial_title,text,OA_REGIONAL,serial_identity,SERIES_KINDS
import audit_serials as audit
import serials

REPORT=CONFIG/'catalogue-audit.json'
GROUPS=CONFIG/'catalogue-groups.json'
START=2010

def registry():
    rows={}
    for line in (CONFIG/'journals.tsv').read_text(encoding='utf-8').splitlines():
        if not line or line.startswith('#'):continue
        name,ids=line.split('\t')
        codes=ids.split()
        if not codes or any(code in other for _,other in rows.values() for code in codes):
            raise ValueError('Duplicate journal code: '+name)
        rows[codes[0]]=(name,codes)
    return rows

def groups():
    return {**{code:list(v[1]) for code,v in serials.VENUES.items()},
            **{key:ids.split() for key,ids in read(GROUPS).items()}}

@lru_cache(maxsize=4096)
def title_id(name):
    return serials.TRACKED.get(serials.serial_key(serial_title(name) or name),'')

def sources(key):
    if key=='regional':return dict(OA_REGIONAL)
    if key=='extra':return read(CONFIG/'openalex-companion.json')
    if key=='pnas':return {'S125754415':serials.PNAS}
    if key!='core':raise ValueError('Unknown OpenAlex group')
    return {'S36624081':serials.GRL,'S119230507':serials.EPSL}

def oa_query(ids,year):
    return ('primary_location.source.id:'+'|'.join(sorted(ids))+',type:article,'
            f'from_publication_date:{year}-01-01,to_publication_date:{year}-12-31')

def seal(path,ids,year,total):
    # No abstracts or publisher payloads in the repository.
    write(path.with_suffix('.done'),dict(query=oa_query(ids,year),total=total,
          digest=hashlib.sha256(path.read_bytes()).hexdigest()))

def _pages(ids,year):
    """Check the full query, partitioning before the public 10,000-work limit."""
    from fetch import get
    from supplement import API,OA_FIELDS
    results={};expected=None
    for page in range(1,101):
        time.sleep(3.8)
        data=get(API,dict(filter=oa_query(ids,year),per_page=100,
                 sort='publication_date:desc',page=page,select=OA_FIELDS))
        count=int(data['meta']['count'])
        if expected is not None and count!=expected:raise ValueError('Annual count changed')
        expected=count
        if count>10000:
            if len(ids)<2:raise ValueError('Split this source into smaller dates before proceeding')
            keys=sorted(ids);mid=len(keys)//2
            for part in (keys[:mid],keys[mid:]):
                items=_pages({k:ids[k] for k in part},year)
                if results.keys() & items.keys():raise ValueError('Overlap between journal groups')
                results.update(items)
            break
        for item in data['results']:
            if item['id'] in results:raise ValueError('Duplicate work ID')
            results[item['id']]=item
        if len(results)>=count or not data['results']:break
    if len(results)!=expected:raise ValueError('Incomplete OpenAlex year')
    return results

def fetch_year(folder,key,year):
    """Require ID, issue year and ISSN checks before committing a receipt."""
    from fetch import pack
    ids=sources(key)
    folder.mkdir(exist_ok=True,parents=True)
    path=folder/(str(year)+'.json.gz')
    issns={c:k for k,(_,codes)in registry().items()for c in codes}
    def checked(file):source_year(file,year,defaultdict(Counter),issns,ids)
    if path.exists() and path.with_suffix('.done').is_file():
        checked(path)
        return
    results=_pages(ids,year)
    tmp=folder/(str(year)+'.working')
    try:
        tmp.write_bytes(gzip.compress(pack(list(results.values())).encode(),3))
        seal(tmp,ids,year,len(results))
        checked(tmp)
        tmp.replace(path)
        tmp.with_suffix('.done').replace(path.with_suffix('.done'))
    finally:
        tmp.unlink(missing_ok=True)
        tmp.with_suffix('.done').unlink(missing_ok=True)

def source_year(path,year,years,issns,ids):
    raw=path.read_bytes()
    mark=read(path.with_suffix('.done'),{})
    if mark.get('query')!=oa_query(ids,year) or mark.get('digest')!=hashlib.sha256(raw).hexdigest():
        raise ValueError('OpenAlex listing lacks an exact receipt')
    rows=json.loads(gzip.decompress(raw))
    if mark.get('total')!=len(rows):raise ValueError('Truncated OpenAlex year')
    seen=set()
    for item in rows:
        key=item.get('id')
        if (not key or key in seen or item.get('type')!='article' or
                item.get('publication_date','')[:4]!=str(year)):
            raise ValueError('Duplicate OpenAlex ID or changed publication date')
        seen.add(key)
        src=item['primary_location']['source']
        name=ids[src['id'].split('/')[-1]]
        code=title_id(name)
        if not code or not any(issns.get(x)==code for x in src['issn']):
            raise ValueError('OpenAlex source mismatch: '+name)
        years[code][year]+=1
    return len(rows)

def inventory(cache,through,*,core=None,regional=None,secondary=None,pnas=None,extra=None,recoveries=None):
    if not START<=through<=now().year:raise ValueError('Invalid last year')
    journals=registry()
    byissn={x:k for k,(_,ids) in journals.items() for x in ids}
    visited=defaultdict(set)
    counts=defaultdict(Counter)
    add=defaultdict(Counter)
    done={};seen=set();missing={};other=Counter()
    markers=[];checked_oa={}
    for label,ids in groups().items():
        path=(core or cache) if label in serials.VENUES else cache
        done[label]={}
        for year in range(START,through+1):
            _,marker=audit.paths(path,label,year)
            if not marker.is_file():continue
            # A partially written or tampered cache must not count.
            articles,header=audit.inspect(path,label,year)
            markers.append(header['at'])
            done[label][year]=len(articles)
            for key in ids:visited[key].add(year)
            for doc in articles:
                key=doi(doc['DOI'])
                if key in seen:continue
                seen.add(key)
                name=text(doc.get('container-title'))
                matched=title_id(serial_identity(name,key,doc.get('ISSN')))
                declared={byissn[x]for x in doc.get('ISSN',[]) if x in byissn}
                if not matched and len(declared)==1:matched=next(iter(declared))
                if declared and matched not in declared:matched=''
                if matched in journals:counts[matched][year]+=1
                else:other[name[:150] or '(missing)']+=1
                if not text(doc.get('title'),850,title=True):missing[key]=matched
    oa_titles={};checks=defaultdict(set)
    for key,folder in [('regional',regional),('core',secondary),('pnas',pnas),('extra',extra)]:
        if not folder:continue
        ids=sources(key)
        oa_titles[key]=sorted(set(title_id(name) for name in ids.values()))
        if not all(oa_titles[key]):raise ValueError('Unknown secondary title')
        checked_oa[key]={}
        for year in range(START,through+1):
            path=folder/(str(year)+'.json.gz')
            if not path.exists():continue
            checked_oa[key][year]=source_year(path,year,add,byissn,ids)
            for code in oa_titles[key]:checks[code].add(year)
    fixes=recoveries or {}
    unknown=Counter(v for key,v in missing.items() if key not in fixes)
    blanks=Counter(missing.values())
    data={}
    for first,(name,ids) in journals.items():
        confirmed=set.intersection(*(visited[k] for k in ids))
        data[first]=dict(name=name,issn=ids,oaChecked=sorted(checks[first]),checked=sorted(confirmed),crossref=dict(sorted(counts[first].items())),
                         openalex=dict(sorted(add[first].items())),blank=blanks[first],unresolved=unknown[first])
    if not markers:raise ValueError('No checked year files')
    return dict(start=START,through=through,asOf=max(markers),crossref=len(seen),unassigned=sum(other.values()),
                openalex=sum(sum(v.values()) for v in checked_oa.values()),supplement=checked_oa,
                oaTitles=oa_titles,groups=done,filters=groups(),
                missing=len(missing),recovered=sum(key in fixes for key in missing),
                unresolved=sorted(missing.keys()-fixes.keys()),journals=data)

def verify(report):
    start=report['start'];end=report['through']
    domain=set(range(start,end+1))
    if start!=START or end>now().year or not domain:raise ValueError('Invalid audit years')
    asdate(report['asOf'])
    requested=defaultdict(set)
    oa_years=defaultdict(set)
    if set(report['groups'])!=set(report['filters']):raise ValueError('Missing ISSN receipt')
    for key,windows in report['groups'].items():
        for year,n in windows.items():
            if int(year) not in domain or type(n)!=int or n<0:raise ValueError('Invalid year receipt')
            for issn in report['filters'][key]:requested[issn].add(int(year))
    if sum(sum(m.values()) for m in report['groups'].values())<report['crossref']:
        raise ValueError('More records than fetched')
    if set(report['supplement'])!=set(report['oaTitles']):raise ValueError('Missing OpenAlex journal list')
    aligned=set()
    for key,windows in report['supplement'].items():
        expected={title_id(v) for v in sources(key).values()}
        if not all(expected) or report['oaTitles'][key]!=sorted(expected) or aligned & expected:
            raise ValueError('Changed or overlapping OpenAlex journal groups')
        aligned.update(expected)
        for year,n in windows.items():
            if int(year) not in domain or type(n)!=int or n<0:raise ValueError('Invalid OpenAlex receipt')
            for code in report['oaTitles'][key]:oa_years[code].add(int(year))
    if sum(sum(m.values()) for m in report['supplement'].values())!=report['openalex']:
        raise ValueError('Incomplete OpenAlex reconciliation')
    if len(set(report['unresolved']))!=len(report['unresolved']) or not all(doi(k)==k for k in report['unresolved']):
        raise ValueError('Invalid missing title list')
    totals=Counter()
    for code,row in report['journals'].items():
        if (not row['issn'] or row['issn'][0]!=code or len(set(row['checked']))!=len(row['checked']) or
            not set(row['checked'])<=domain or not 0<=row['unresolved']<=row['blank']):
            raise ValueError('Invalid audit row: '+code)
        if row['checked']!=sorted(set.intersection(*(requested[i] for i in row['issn']))) or row['oaChecked']!=sorted(oa_years[code]):
            raise ValueError('Unsupported coverage claim: '+code)
        if not {int(k) for k in row['openalex']}<=oa_years[code]:raise ValueError('Missing source check')
        for source in ['openalex','crossref']:
            for key,n in row[source].items():
                if int(key) not in domain or type(n)!=int or n<=0:raise ValueError('Invalid audit count')
                totals[source]+=n
    if (totals['crossref']+report['unassigned']!=report['crossref'] or totals['openalex']!=report['openalex']
        or report['recovered']+len(report['unresolved'])!=report['missing']):
        raise ValueError('Reconciliation totals disagree')

def compact(report,library=()):
    verify(report)
    entries=[]
    selected=defaultdict(Counter)
    for p in library:
        label=p.get('journal','')
        if p['kind']!=SERIES_KINDS.get(label,'article'):continue
        if not label:continue
        code=title_id(label) or title_id(label.partition(' · ')[0])
        if code:selected[code][label]+=1
    for k,(name,issns) in registry().items():
        row=report['journals'].get(k)
        if not row or issns!=row['issn']:
            # A newly watched journal is live immediately. No inherited audit.
            row={'checked':[],'crossref':{},'openalex':{},'unresolved':0,'oaChecked':[]}
        entries.append([name,issns,row['checked'],sum(row['crossref'].values()),
                        sum(row['openalex'].values()),row['unresolved'],
                        [list(pair) for pair in sorted(selected[k].items())],row['oaChecked']])
    return {**{k:report[k] for k in ('start','through','asOf','crossref','openalex','unassigned','missing','recovered','unresolved')},'rows':entries,'series':SERIES_KINDS,
            'monitored':[row.split('\t')[1].split()[0] for row in serials.monitored_rows()]}

if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--cache',type=Path,default=CACHE/'journal-years')
    args.add_argument('--core',type=Path)
    args.add_argument('--regional',type=Path)
    args.add_argument('--secondary',type=Path)
    args.add_argument('--pnas',type=Path)
    args.add_argument('--extra',type=Path)
    args.add_argument('--oa-fetch',choices=('core','regional','pnas','extra'))
    args.add_argument('--through',type=int,default=now().year)
    args.add_argument('--fetch',choices=groups())
    args.add_argument('--publish',action='store_true')
    o=args.parse_args()
    if o.oa_fetch:
        folder={'regional':o.regional,'core':o.secondary,'pnas':o.pnas,'extra':o.extra}[o.oa_fetch]
        if not folder:args.error('Set --regional, --pnas, --extra or --secondary for this OpenAlex inventory')
        for y in range(o.through,START-1,-1):fetch_year(folder,o.oa_fetch,y)
    if o.fetch:
        target=(o.core or o.cache)if o.fetch in serials.VENUES else o.cache
        for y in range(o.through,START-1,-1):
            docs,_=audit.ensure(target,o.fetch,y)
            print(o.fetch,y,len(docs),flush=True)
    if o.publish or not (o.fetch or o.oa_fetch):
        x=inventory(o.cache,o.through,core=o.core,regional=o.regional,secondary=o.secondary,pnas=o.pnas,extra=o.extra,
                    recoveries=read(CONFIG/'catalogue-recoveries.json',{}))
        verify(x)
        for label in ('crossref','openalex','unassigned','missing','recovered'):print(label,x[label])
        if o.publish:write(REPORT,json.dumps(x,ensure_ascii=False,indent=2))
