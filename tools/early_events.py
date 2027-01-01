"""Resumable source snapshots for the 2000–09 extension. No live records overwritten."""
from __future__ import annotations
import argparse,collections,hashlib,time
from concurrent.futures import ThreadPoolExecutor
from catalogue import *
import bulletin,ocean,discover
from fetch import CACHE
FOLDER=CACHE/'early'
YEARS=range(2000,2010)
def snapshot_one(name,fetcher,delay=2):
    path=FOLDER/(name+'.json')
    if not path.is_file():
        time.sleep(delay)
        raw=fetcher()
        write(path,raw)
    return read(path)
def supplement(year):
    start=str(year)+'-01-01'
    end=str(year)+'-12-31T23:59:59.999'
    count=snapshot_one(f'count-{year}',lambda:int(get(USGS.rsplit('/',1)[0]+'/count',
                        dict(starttime=start,endtime=end,minmagnitude=6.5,eventtype='earthquake'),text=True)))
    group=snapshot_one(f'regional-{year}',lambda:quakes('usgs',start,end,4,china=True))
    print(year,count,len(group),flush=True)

def controls():
    # Independent cross-check of the older installation's event IDs.
    for year in range(2010,now().year+1):
        end=min(iso(now()),f'{year}-12-31T23:59:59.999Z')
        rows=snapshot_one(f'control-{year}',lambda:quakes('usgs',f'{year}-01-01',end,6.5))
        print('USGS validation',year,len(rows),flush=True)

def fetch_solutions(src):
    if src=='control':return controls()
    for year in (range(2008,2010) if src=='china' else YEARS):
        try:
            if src=='regional':supplement(year)
            elif src in ('usgs','emsc'):
                threshold=5.0 if src=='usgs' else 5.5
                group=snapshot_one(f'{src}-{year}',lambda:quakes(src,f'{year}-01-01',f'{year}-12-31T23:59:59.999',threshold))
                if not group:raise ValueError('empty bulletin')
                print(src,year,len(group),flush=True)
            elif src=='noaa':
                for item in ('waves','significant'):
                    vals=snapshot_one(f'{item}-{year}',lambda:ocean.hazard(item,year,year))
                    print(item,year,len(vals),flush=True)
            elif src=='china':
                for area,mag in [('china',4.5),('foreign',6.5)]:
                    seen=set();total=pages=0;until=None
                    for page in range(1,86):
                        group,n,last=snapshot_one(f'{area}-{year}-{page}',lambda:bulletin.fetch_page(year,area,mag,until=until,attempts=2),3)
                        if page==1:total=n;pages=last
                        seen.update(v['id']for v in group)
                        if n<=20 or not group:break
                        cursor=group[-1]['time'][:10]
                        if until and cursor>=until:raise ValueError('dense or repeated bulletin day')
                        until=cursor
                    if len(seen)!=total:raise ValueError(f'incomplete agency bulletin {len(seen)} of {total}')
                    print(area,year,len(seen),total,flush=True)
        except RateLimited:
            print(src,year,'rate limit',flush=True);break
        except Exception as exc:print(src,year,type(exc).__name__,str(exc)[:125],flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('sources',nargs='+',choices=['usgs','emsc','noaa','china','regional','control'])
    with ThreadPoolExecutor(max_workers=4) as ex:list(ex.map(fetch_solutions,ap.parse_args().sources))
