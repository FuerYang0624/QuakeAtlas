"""Verify and stage the 2000–2009 extension from private, resumable snapshots.

Existing QA numbers and publication dates are immutable. Run a dry review,
inspect CACHE/review, then use --apply only on an isolated checkout.
"""
from __future__ import annotations
import argparse,gzip,hashlib,json,re
from collections import Counter,defaultdict
from fetch import CACHE,CONFIG,DATA,now,iso,asdate,BJ,read,write
from catalogue import Pool,cases,jsonlines,present,publishable,save,distance
from associate import Index,FOCUS,mags,matchesmag
from library import collect,files,commit_works,pinned
from intake import reconcile_versions
from metadata import crossref,crossref_alerts,doi,valid_date,supported_language
import directories,discover,isc_links,leads,observatories,serials,source_products,usgs_works

YEARS=range(2000,2010)
POOL=CACHE/'early'
SCRATCH=CACHE/'retro'
REVIEW=CACHE/'review'
def blocks(name):
    for receipt in sorted((SCRATCH/name).glob('*.receipt')):
        payload=receipt.with_suffix('.gz').read_bytes()
        obj=read(receipt)
        if hashlib.sha256(payload).hexdigest()!=obj['sha256']:raise ValueError(receipt)
        rows=json.loads(gzip.decompress(payload))
        if len(rows)!=obj['count'] or len(rows)!=obj.get('total',len(rows)):raise ValueError(receipt)
        yield from rows

def peak(e):return max(v['m']for v in e['solutions'].values())

def inventory():
    pool=Pool()
    totals={}
    for y in YEARS:
        rows=read(POOL/f'usgs-{y}.json')
        pool.add('usgs',rows)
        ids={v['id']for v in rows if v['properties']['mag']>=6.5}
        if len(ids)!=read(POOL/f'count-{y}.json') or not all(('usgs',k)in pool.ids for k in ids):
            raise ValueError(f'Incomplete USGS coverage, {y}')
        totals[str(y)]=len(ids)
    for y in YEARS:
        pool.add('usgs',(v for v in read(POOL/f'regional-{y}.json',[])if v['properties']['mag']<5))
        pool.add('emsc',read(POOL/f'emsc-{y}.json'))
    for area in ('china','foreign'):
        for path in sorted(POOL.glob(area+'-*.json')):pool.add('cenc',read(path)[0])
    for source in ('significant','waves'):pool.supplement(source,read(POOL/(source+'.json')))
    labels={v['id']for v in cases()}
    for event in pool.events:
        event.update(present(event['solutions']))
        if not '2000'<=event['t']<'2010':raise ValueError('Out-of-period earthquake')
        for item in event['solutions'].values():
            if item['id']in labels:event['key']=item['id'];break
    return pool,totals

def trial(pool,origins,offset):
    # A temporary number only exists in memory. Include all plausible
    # competitors when checking dates and magnitudes among aftershocks.
    cited={id(e) for e,v in directories.pairs(pool,origins) if v.get('dois')}
    group=[e for e in pool.events if publishable(e) or e.get('key') or e.get('wave')
           or id(e) in cited or e['cn'] and e['m']>=4.5 or e['m']>=6]
    for i,e in enumerate(sorted(group,key=lambda a:(a['t'],a['lon'])),offset+1):e['id']=i
    for name,raw in (('isc',origins),('gcmt',blocks('gcmt')),('gfz',blocks('gfz')),('geoscope',blocks('geoscope'))):
        print('Matched',name,directories.attach(pool,name,raw))
    return group

def publications(refs,known,subjects,status):
    blocked=set(status.get('withdrawn',{}))
    for f in ('exclude','mirrors'):
        blocked.update(read(CONFIG/(f+'.json'),{}))
    today=now().astimezone(BJ).date().isoformat()
    raw={}
    for source in ('refs','title','core','target'):
        for rec in blocks(source):
            k=doi(rec.get('DOI'))
            if not k:continue
            if rec.get('update-to'):
                blocked.update(crossref_alerts(rec));continue
            if k in raw:continue
            title=(rec.get('title')or[''])[0]
            if k not in refs and not FOCUS.search(title+' '+str(rec.get('abstract',''))[:900]):continue
            raw[k]=rec
    incoming=[crossref(x) for x in raw.values()]
    incoming.extend(blocks('cn'))
    incoming.extend(blocks('regional'))
    incoming.extend(usgs_works.warehouse(x,today) for x in blocks('warehouse'))
    for path in sorted(POOL.glob('deposits-*.json')):incoming.extend(read(path)['rows'])
    # Later papers can enter via a second, independent evidence path.
    incoming.extend(p for k,p in subjects.items() if k in refs or re.search(r'200\d|wenchuan|汶川|sumatra|denali|bhuj|aquila',p['title'],re.I))
    for p in incoming:
        if p and p.get('id','').startswith('oa-w'):
            from metadata import clean_magnitude
            p['title']=clean_magnitude(p['title'])
    return [p for p in incoming if p and p['id'] not in blocked and p['id'] not in known
            and p['date']<=today and valid_date(p['date']) and
            supported_language(p['kind'],p['title']) and (p['kind']!='article' or p.get('journal'))]

def trim(new,refs,trial_ids):
    # The same-day geography of a megathrust and its aftershocks overlaps.
    # A regional label and a calendar date alone cannot attest a second study.
    large=[v for v in trial_ids.values() if peak(v)>=7.5]
    shadow={i for i,e in trial_ids.items() if peak(e)<6.5 and any(
        x['t'][:10]==e['t'][:10] and distance(x,e)<650 for x in large)}
    verified=read(CONFIG/'associations.json',{})
    for k,p in list(new.items()):
        hits=[]
        for ident,why in zip(p['events'],p['proof']):
            if ident not in trial_ids:continue
            if ident in shadow and k not in verified and ident not in refs.get(k,()) and not matchesmag(trial_ids[ident],mags(p['title'])):continue
            if k not in verified and k in refs and ident not in refs[k] and '日期' not in why:continue
            hits.append((ident,why))
        if not hits:del new[k];continue
        p.update(events=[i for i,_ in hits],proof=[r for _,r in hits])
    reconcile_versions(new)

def choose(group,items,start,stamp):
    witnesses=defaultdict(list)
    for k,r in items.items():
        if r['kind']not in ('article','preprint'):continue
        for ident,why in zip(r['events'],r['proof']):
            if why!='版本关联':witnesses[ident].append(k)
    remap={}
    retained=[]
    for e in sorted(group,key=lambda e:e['id']):
        i=e.pop('id')
        if peak(e)<6.5 and not witnesses[i]:continue
        j=start+len(retained)+1
        remap[i]=j
        e.update(id=j,indexedAt=stamp)
        if peak(e)<6.5:e['discovered']=sorted(witnesses[i])[0]
        retained.append(e)
    for k,p in list(items.items()):
        hits=[(remap[i],v)for i,v in zip(p['events'],p['proof']) if i in remap]
        if not hits:del items[k];continue
        p.update(events=[i for i,v in hits],proof=[v for i,v in hits])
    reconcile_versions(items)
    return retained

def observations(apply):
    out={}
    water=list(jsonlines(observatories.FOLDER/'water.jsonl'))
    prior=read(observatories.FOLDER/'water-checks.json')
    for year in YEARS:
        obj=read(POOL/f'water-{year}.json')
        if not obj:
            if apply:raise ValueError(f'Missing water snapshot {year}')
            continue
        if str(year) in prior:raise ValueError('Already contains historical water records')
        if any(row[0][:4]!=str(year) for row in obj['rows']):raise ValueError(year)
        water.extend(obj['rows'])
        prior[str(year)]=dict(at=obj['at'],raw=obj['count'],eligible=len(obj['rows']))
    if len(water)!=len({r[3] for r in water}):raise ValueError('Duplicate water records')
    out.update(water=sorted(water))
    out['water-checks']={k:prior[k] for k in sorted(prior)}
    current={x['id']:x for x in jsonlines(source_products.ROOT/'models.jsonl')}
    wanted={k for k,v in read(POOL/'finite.json').items()if '2000'<=v['t']<'2010'}
    added={r['id']:r for r in (read(v) for v in sorted((POOL/'models').glob('*.json')))}
    if wanted!=added.keys():raise ValueError('Unverified finite-fault products')
    current.update(added)
    out['models']=sorted(current.values(),key=lambda x:x['id'])
    national=read(source_products.ROOT/'nied.json')
    paths={v['path'] for v in national}
    out['nied']=national+[x for x in read(POOL/'nied.json') if x['path'] not in paths and x['t']<'2010']
    return out

def checks(baseline):
    existing={s['id']for e in baseline if (s:=e['solutions'].get('usgs'))}
    result={}
    for y in range(2010,now().year):
        ctrl=read(POOL/f'control-{y}.json')
        if not ctrl:raise ValueError(f'Control missing, {y}')
        ids={v['id'] for v in ctrl}
        if not ids<=existing:raise ValueError(f'Missing USGS identifiers for {y}')
        result[str(y)]=len(ids)
    counts={}
    for name,size in [('isc',10),('core',20),('title',70),('warehouse',40),('regional',40),('gcmt',10)]:
        receipts=list((SCRATCH/name).glob('*.receipt'))
        if len(receipts)!=size:raise ValueError('Incomplete input: '+name)
        counts[name]=dict(windows=len(receipts),rows=sum(read(f)['count']for f in receipts))
    return result,counts

def expand(apply):
    baseline=list(jsonlines(DATA/'events.jsonl'))
    if any(e['t']<'2010' for e in baseline):raise ValueError('History already present')
    start=max(e['id']for e in baseline)
    status=read(DATA/'status.json')
    old,subjects=files(),serials.load()
    pool,totals=inventory()
    origins=list(blocks('isc'))
    if {o['t'][:4] for o in origins}!={str(y) for y in YEARS}:raise ValueError('Partial ISC snapshot')
    group=trial(pool,origins,start)
    index=Index(baseline+group)
    refs=isc_links.references(group,origins)
    rows=publications(refs,old,subjects,status)
    print('Review',len(group),'candidates,',len(rows),'records,',len(refs),'ISC DOIs')
    additions=collect(rows,index,references=refs)
    trim(additions,refs,{e['id']:e for e in group})
    stamp=iso(now())
    chosen=choose(group,additions,start,stamp)
    print('Accounted for',len(chosen),'events,',len(additions),'records')
    events=baseline+chosen
    observations_new=observations(apply)
    if apply:
        observatories.commit(observations_new)
        source_products.commit(observations_new)
    current=pinned({**old,**additions},Index(events))
    if old.keys()-current.keys():raise ValueError('Unexpected deletion')
    day=asdate(stamp).astimezone(BJ).date().isoformat()
    for k in additions:current[k].update(added=day,indexedAt=stamp)
    serials.transfer(subjects,current)
    # General methods and scenarios can enter the three leading serials'
    # subject index, but can never create a small event or inflate its count.
    studies=[p for p in rows if p['id'] not in subjects and p['date']<'2010' and serials.venue(p)]
    remaining=serials.refresh(subjects,studies,current,status.get('withdrawn',{}),stamp)
    serials.recover_editions(subjects,current,remaining,status.get('withdrawn',{}))
    # Linking is not a new publication, or even a new accession.
    for k in subjects.keys()&current.keys():
        for field in ('added','indexedAt'):
            if field in subjects[k]:current[k][field]=subjects[k][field]
            else:current[k].pop(field,None)
    print('New priority subjects',Counter(serials.venue(remaining[k])for k in remaining.keys()-subjects.keys()))
    seen=Counter(i for p in additions.values()for i in p['events'])
    save(REVIEW/'events.jsonl',chosen)
    save(REVIEW/'new.jsonl',(additions[k]for k in sorted(additions)))
    save(REVIEW/'no-link.jsonl',(dict(id=p['id'],title=p['title'],refs=refs[p['id']])for p in rows if p['id']in refs and p['id']not in additions))
    print('Published',Counter(p['kind']for p in additions.values()))
    print('Anchors',Counter(s for p in additions.values()for s in p['proof']).most_common(9))
    print('Top',[(e.get('key',e['id']),seen[e['id']])for e in sorted(chosen,key=lambda e:-seen[e['id']])[:10]])
    print('Dropped subjects',len(subjects.keys()-remaining.keys()-current.keys()))
    print('Uncovered custom cases',[e['key']for e in group if e.get('key')and not e.get('id')])
    if not apply:return
    prior_counts,counts=checks(baseline)
    for y in YEARS:
        if sum(1 for e in chosen if (u:=e['solutions'].get('usgs')) and u['t'][:4]==str(y)and u['m']>=6.5)!=totals[str(y)]:
            raise ValueError(f'Incomplete USGS match {y}')
        if not (POOL/f'deposits-{y}.json').exists():raise ValueError('Missing archive year')
    extra=discover.persist(e for e in pool.events if not e.get('id') and discover.eligible(e) and 'noaa'not in e['solutions'])
    pending=[*extra,*jsonlines(discover.RESERVE)]
    save(discover.RESERVE,pending)
    save(DATA/'events.jsonl',events)
    save(leads.PATH,[r for r in jsonlines(leads.PATH) if r['id']not in current])
    commit_works(current)
    serials.commit(remaining)
    status['candidateEvents']=len(pending)
    status['iscQueue']={k:v for k,v in status.get('iscQueue',{}).items() if k not in current}
    for field in ('pending','cooldown'):
        status[field]={k:v for k,v in status.get(field,{}).items()if k in current or k in remaining}
    write(DATA/'status.json',json.dumps(status,ensure_ascii=False,indent=2))
    lost=subjects.keys()-remaining.keys()-current.keys()
    if lost:raise ValueError('Unexplained missing subject editions: '+str(sorted(lost)[:10]))
    summary=dict(at=stamp,fromYear=2000,toYear=2009,usgsM65=totals,controlM65=prior_counts,
                 events=len(chosen),large=sum(peak(e)>=6.5 for e in chosen),
                 windows=counts,prioritySubjects=len(remaining.keys()-subjects.keys()),
                 papers=dict(Counter(v['kind']for v in additions.values())),agency=counter_agency(chosen),
                 source='https://earthquake.usgs.gov/fdsnws/event/1/',isc='https://doi.org/10.31905/EJ3B5LV6')
    write(DATA/'history-check.json',json.dumps(summary,ensure_ascii=False,indent=2))

def counter_agency(events):
    return {k:sum(k in e or k in e['solutions']for e in events)for k in ('usgs','emsc','cenc','ncei','wave','isc','gcmt','gfz','geoscope')}

if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--apply',action='store_true')
    expand(args.parse_args().apply)
