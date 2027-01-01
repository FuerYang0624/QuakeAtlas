"""Download a public snapshot for independent reconstruction or offline audit."""
from fetch import *
def survey():
    folder=CACHE/'raw'; folder.mkdir(parents=True,exist_ok=True)
    stamp=now();end=stamp.strftime('%Y-%m-%dT%H:%M:%S')
    audit={}
    for source in ('usgs','emsc','cenc'):
        for key,mag,domestic in ([('world',5.5,False),('near',4.5,True)] if source!='cenc' else [('china',0,True)]):
            name=source+'-'+key
            try:
                if source=='cenc':rows=quakes(source,'2000-01-01',end,mag,domestic)
                else:
                    # Stay well below the agencies' request limit in populous years.
                    rows=[]
                    for year in range(2000,stamp.year+1,5):
                        stop=min(end,f'{year+4}-12-31T23:59:59.999')
                        rows.extend(quakes(source,f'{year}-01-01',stop,mag,domestic))
                        time.sleep(1.7)
                if len(rows)<50:raise ValueError('sparse response')
                write(folder/(name+'.json'),rows)
                audit[name]=len(rows)
            except Exception as e:audit[name]=type(e).__name__+' '+str(getattr(e,'code',''))
            print(name,audit[name],flush=True)
            time.sleep(1.7)
    write(folder/'survey.json',dict(at=iso(stamp),counts=audit))
    if not any(isinstance(audit.get(k+'-world'),int) for k in ('usgs','emsc')):sys.exit(1)
if __name__=='__main__':survey()
