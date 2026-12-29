"""Supplementary tsunami and significant earthquake metadata from NOAA NCEI."""
from fetch import *
BASE='https://www.ngdc.noaa.gov/hazel/hazard-service/api/v1/'
def hazard(which,start=2010):
    for name in (['tsunamis','tsunamis/events'] if which=='waves' else ['earthquakes']):
        try:
            response=get(BASE+name,{'minYear':start},timeout=36,attempts=2)
            rows=response if isinstance(response,list) else response.get('items',[])
            if len(rows)>0 and 'year' in rows[0]:
                return [x for x in rows if int(x.get('year') or 0)>=start]
        except (KeyError,ValueError,OSError,RateLimited):pass
    raise ValueError('no usable NOAA records')
if __name__=='__main__':
    for what in ('waves','significant'):
        try:
            a=hazard(what);write(CACHE/'raw'/('noaa-'+what+'.json'),a)
            print(what,len(a))
        except Exception as exc:print(type(exc).__name__)
