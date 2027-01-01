"""Supplement title search with earthquake/tsunami subject metadata from OpenAlex."""
from __future__ import annotations
import argparse
import gzip
import time
from datetime import date
from fetch import CACHE, RateLimited, get, now, pack, write
from supplement import API, CORE_VENUES, OA_FIELDS

# Query scopes are candidate generators only. An assigned topic is not event evidence.
SCOPES='T10110|T14146'

def where(start,end,archive=False):
    clauses=['primary_topic.id:'+SCOPES, 'type:article' if archive else 'type:article|preprint',
             'from_publication_date:'+start,'to_publication_date:'+end]
    # A separate journal replay already covers the historical core venues.
    if archive:clauses+=['has_abstract:true','has_doi:true','primary_location.source.id:!'+'|'.join(CORE_VENUES)]
    return ','.join(clauses)

def fetch_page(filters,page):
    return get(API,dict(filter=filters,select=OA_FIELDS,sort='publication_date:desc',per_page=200,page=page),timeout=40,attempts=1)

def incremental(probe):
    query=where(probe.start(18),now().date().isoformat())
    for page in range(1,5):
        time.sleep(2)
        a=fetch_page(query,page)
        yield a['results']
        if page*200>=a['meta']['count'] or len(a['results'])<200:return
    probe.issue('page limit')

def backfill(first,last,request_limit,delay):
    if not 2000<=first<=last<=now().year:raise ValueError('invalid year range')
    out=CACHE/'harvest'/'oa'
    out.mkdir(exist_ok=True,parents=True)
    calls=0
    for year in range(last,first-1,-1):
        start=f'{year}-01-01';end=min(now().date(),date(year,12,31)).isoformat()
        target=out/f'focus-{year}'
        if target.with_suffix('.done').exists():continue
        query=where(start,end,True)
        total=None
        for page in range(1,51):
            file=out/f'focus-{year}-{page:02d}.gz'
            if file.exists():
                import json
                if len(json.loads(gzip.decompress(file.read_bytes())))==200:continue
            if calls>=request_limit:return
            calls+=1
            if calls>1:time.sleep(max(delay,3.0))
            try:result=fetch_page(query,page)
            except RateLimited:
                print('Rate limited. Existing pages retained.');return
            except (OSError,ValueError) as exc:
                print('Paused on',type(exc).__name__);return
            if result['meta'].get('cost_usd',0)>0.0001:raise RuntimeError('Unexpected query cost')
            rows=result['results']
            if total is None:total=int(result['meta']['count'])
            if len(rows)<200 and (page-1)*200+len(rows)<total:
                raise RuntimeError('incomplete subject page')
            tmp=file.with_suffix('.tmp')
            tmp.write_bytes(gzip.compress(pack(rows).encode(),2))
            tmp.replace(file)
            print(year,page,len(rows),total,'requests',calls,flush=True)
            if page*200>=total:
                write(target.with_suffix('.done'),dict(start=start,end=end,total=total,pages=page))
                break
        else:raise RuntimeError('split the window before continuing')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--first',type=int,default=2000)
    parser.add_argument('--last',type=int,default=now().year)
    parser.add_argument('--limit',type=int,default=10)
    parser.add_argument('--delay',type=float,default=5.0)
    args=parser.parse_args()
    backfill(args.first,args.last,args.limit,args.delay)
