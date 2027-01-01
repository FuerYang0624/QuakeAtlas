"""One-time public supplementary inventory for the 2000s. No full text or secrets."""
from concurrent.futures import ThreadPoolExecutor
import time
from fetch import CACHE,get,write,now,iso,RateLimited
import ocean,observatories,deposits,metadata

OUT=CACHE/'raw'
def sea():
    for item in ('significant','waves'):
        try:
            records=ocean.hazard(item,2000,2009)
            if not records:raise ValueError('No NOAA records')
            write(OUT/f'early-{item}.json',records)
            print(item,len(records))
        except RateLimited:raise
        except Exception as e:print('NOAA',item,type(e).__name__,str(e)[:100])
    for y in (2004,2009,2006,2007,2005,2000,2001,2002,2003,2008):
        def load(page):
            time.sleep(1.8)
            return get(observatories.RUNUPS,dict(sourceMinYear=y,sourceMaxYear=y,itemsPerPage=200,page=page),
                       timeout=25,attempts=2,size=1800000)
        try:
            rows,total=observatories.validate_pages(load,y,y)
            write(OUT/f'early-water-{y}.json',dict(rows=rows,count=total,at=iso(now())))
            print('NOAA water',y,total,len(rows))
        except RateLimited:raise
        except Exception as e:print('NOAA water',y,type(e).__name__,str(e)[:100])
def data():
    until=iso(now())
    for y in range(2000,2010):
        try:
            rows=deposits.archive(CACHE/'datacite',y,until,page_size=200,retries=2)
            result=[]
            for v in rows.values():
                p=metadata.datacite(v)
                if not p:continue
                p.pop('_abstract',None)
                result.append(p)
            write(OUT/f'early-deposits-{y}.json',dict(rows=result,count=len(rows),at=until))
            print('Repositories',y,len(rows),len(result))
        except RateLimited:raise
        except Exception as e:print('Repositories',y,type(e).__name__,str(e)[:100])
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=2) as pool:
        for task in [pool.submit(sea),pool.submit(data)]:task.result()
    for fn in ['significant','waves',*(f'{k}-{y}'for k in ('water','deposits')for y in range(2000,2010))]:
        if not (OUT/f'early-{fn}.json').exists():raise SystemExit('NOAA inventory incomplete')
