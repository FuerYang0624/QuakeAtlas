"""Small, independently validated event path for a long-running catalogue server.

Capture only public bulletin records. No credentials or personal preferences
are read. A subsequent literature run still checks the complete time overlap.
"""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
import argparse,hashlib
from fetch import DATA,read,write,get,quakes,now,iso,asdate,timedelta,pack
from catalogue import Pool,solution,qualifies,jsonlines,save,present,cases
import discover

DAY='https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson'

def usgs():
    doc=get(DAY,timeout=13,attempts=1,size=6_000_000)
    meta=doc['metadata']
    stamp=meta['generated']/1000
    if (doc.get('type')!='FeatureCollection' or not -90<=now().timestamp()-stamp<=3600
            or meta.get('count')!=len(doc['features'])):raise ValueError('Invalid or stale USGS bulletin')
    return doc['features']

def recent(src,rows,when):
    found={}
    for raw in rows:
        try:v=solution(src,raw)
        except (KeyError,TypeError,ValueError,IndexError):continue
        if not v or not when-timedelta(days=2)<=asdate(v['t'])<=when+timedelta(minutes=3):continue
        if not qualifies({src:v}):continue
        found[v['id']]=raw
    return [found[k]for k in sorted(found)]

def capture():
    at=now()
    result={}
    with ThreadPoolExecutor(max_workers=2) as ex:
        checks={'usgs':ex.submit(usgs),'cenc':ex.submit(quakes,'cenc',None,None,0)}
        for name,f in checks.items():
            try:result[name]=recent(name,f.result(),at)
            except Exception as exc:print(name,type(exc).__name__,flush=True)
    if not result:raise RuntimeError('All public bulletins unavailable')
    return dict(at=iso(at),feeds=result)

def fingerprint(packet):
    # Ignore metadata timestamps, felt reports and changes to unrelated
    # products. Modified origin parameters cause a fresh identity check.
    rows={src:[solution(src,raw) for raw in seq] for src,seq in sorted(packet['feeds'].items())}
    return hashlib.sha256(pack(rows).encode()).hexdigest()

def identify(active,reserve,packet):
    seen=Pool(active+reserve)
    limit=max((e['id']for e in active),default=0)
    candidates=set()
    for src in ('usgs','cenc'):
        for row in recent(src,packet['feeds'].get(src,[]),asdate(packet['at'])):
            v=solution(src,row)
            hit=seen.ids.get((src,v['id']))
            # This fast path never revises an existing agency solution.
            # Reconciliation is the job of the full overlapping pass.
            if hit is not None and hit.get('id'):continue
            seen.add(src,[row])
            hit=seen.ids.get((src,v['id']))
            if hit is not None:candidates.add(id(hit))
    fresh=[]
    labels={v['id'] for v in cases()}
    for e in seen.events:
        if e.get('id') or id(e) not in candidates:continue
        data=present(e['solutions'])
        if (not asdate(packet['at'])-timedelta(days=2)<=asdate(data['t'])<=asdate(packet['at'])+timedelta(minutes=3)
                or not qualifies(e['solutions'])):continue
        e.update(data)
        for s in e['solutions'].values():
            if s['id'] in labels:e['key']=s['id'];break
        fresh.append(e)
    if len(fresh)>60:raise ValueError('Unusual number of new bulletins')
    for n,e in enumerate(sorted(fresh,key=lambda r:(r['t'],r['lon'])),limit+1):
        e.update(id=n,indexedAt=packet['at'])
    # Corrections and extra solutions for an existing event must not leak
    # into this path just because another quake was added in the same pass.
    return sorted(fresh,key=lambda e:e['id'])

def apply(packet):
    if abs((now()-asdate(packet['at'])).total_seconds())>600:raise ValueError('Stale packet')
    before=list(jsonlines(DATA/'events.jsonl'))
    reserve=list(jsonlines(discover.RESERVE))
    fresh=identify(list(jsonlines(DATA/'events.jsonl')),reserve,packet)
    if not fresh:return 0
    seen={(src,s['id'])for e in before for src,s in e['solutions'].items()}
    for e in fresh:
        if not qualifies(e['solutions']) or not e.get('indexedAt'):raise ValueError('Missing event evidence')
        for src,s in e['solutions'].items():
            if (src,s['id'])in seen:raise ValueError('Reused solution')
            seen.add((src,s['id']))
    if len(before)<3000 or before!=sorted(before,key=lambda e:e['id']):raise ValueError('Unexpected catalogue baseline')
    save(DATA/'events.jsonl',[*before,*fresh])
    save(discover.RESERVE,[e for e in reserve if not e.get('id')])
    return len(fresh)

if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('packet')
    print('New events',apply(read(args.parse_args().packet)))
