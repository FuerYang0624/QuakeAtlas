"""One-off ComCat backfill. Only catalogue solutions are stored, without site IDs."""
from __future__ import annotations
import argparse
import time
from datetime import datetime, timedelta
from catalogue import Pool, jsonlines, save, solution, present
from discover import eligible, persist, RESERVE
from fetch import CACHE, DATA, USGS, UTC, get, iso, now, read, write

def fetch(first=2010):
    folder=CACHE/'comcat'
    for year in range(first,now().year+1,3):
        begin=datetime(year,1,1,tzinfo=UTC)
        end=min(datetime(year+3,1,1,tzinfo=UTC)-timedelta(seconds=1),now())
        stop=end.date().isoformat()
        file=folder/f'm5-{year}-{stop}.json'
        if not file.exists():
            time.sleep(4)
            data=get(USGS,dict(format='geojson',starttime=iso(begin),endtime=stop+'T23:59:59.999Z',
                     minmagnitude=5,maxmagnitude=5.49999,eventtype='earthquake',
                     orderby='time-asc',limit=19999),timeout=82,attempts=2)
            if data.get('type')!='FeatureCollection' or len(data['features'])>=19999:
                raise ValueError('Unexpected catalogue size')
            write(file,data['features'])
        rows=read(file)
        print(year,stop,len(rows),flush=True)
        yield from rows

def extend(events,previous,rows):
    active=Pool(events)
    waiting=Pool(dict(row) for row in previous)
    for row in rows:
        s=solution('usgs',row)
        if not s or not 5<=s['m']<5.5:continue
        if ('usgs',s['id'])in active.ids or ('usgs',s['id'])in waiting.ids:continue
        if active.closest(s,dt=12,km=35,dm=.65) or waiting.closest(s,dt=12,km=35,dm=.65):continue
        waiting.add('usgs',[row])
    for p in waiting.events:p.update(present(p['solutions']))
    return [p for p in waiting.events if eligible(p)]

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--write',action='store_true',help='opt in to saving the candidate pool under data/')
    parser.add_argument('--first',type=int,default=2010)
    args=parser.parse_args()
    if not 2010<=args.first<=now().year:raise ValueError('invalid starting year')
    ev=list(jsonlines(DATA/'events.jsonl'))
    old=list(jsonlines(RESERVE))
    result=extend(ev,old,fetch(args.first))
    if len(result)<len(old):raise ValueError('Check existing candidates before replacing them')
    print('Reserve',len(old),'to',len(result),flush=True)
    save(RESERVE if args.write else CACHE/'pool-preview.jsonl',persist(result))
