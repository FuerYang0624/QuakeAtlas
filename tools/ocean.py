"""Supplementary NOAA NCEI tsunami and significant earthquake observations."""
from fetch import *
BASE='https://www.ngdc.noaa.gov/hazel/hazard-service/api/v1/'
def hazard(which,start=2000,until=None):
    path=BASE+('tsunamis/events' if which=='waves' else 'earthquakes')
    def one(a,b):
        obj=get(path,{'minYear':a,'maxYear':b,'limit':2000},timeout=40,attempts=2)
        rows=obj if isinstance(obj,list)else obj.get('items')
        if not isinstance(rows,list):raise ValueError('Missing NOAA records')
        if not all('year'in p and a<=int(p['year'])<=b for p in rows):raise ValueError('unexpected date range')
        if len(rows)>=200 or (isinstance(obj,dict) and obj.get('hasMore')):
            if a==b:raise ValueError('possible page boundary')
            mid=(a+b)//2
            time.sleep(1.5);left=one(a,mid)
            time.sleep(1.5);return left+one(mid+1,b)
        return rows
    rows=one(start,until or now().year)
    if not until and start<=2010 and len(rows)<200:raise ValueError('unexpectedly short response')
    return rows
if __name__=='__main__':
    for what in ('waves','significant'):
        try:
            a=hazard(what);write(CACHE/'raw'/('noaa-'+what+'.json'),a)
            print(what,len(a),flush=True)
        except Exception as exc:print(type(exc).__name__,str(exc)[:80],flush=True)
