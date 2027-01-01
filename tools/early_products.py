"""Verify each historical finite-fault product against its own official ComCat ID."""
import time
from fetch import CACHE,get,read,write,RateLimited,USGS
import source_products as ff
from regional_models import load_japan
from update import Probe
def collect():
    folder=CACHE/'early'
    if not (folder/'finite.json').exists():
        catalog=ff.inventory(get(USGS,dict(format='geojson',producttype='finite-fault',
                          starttime='2000-01-01',limit=ff.MAX_RESULTS),size=6500000))
        write(folder/'finite.json',catalog)
    if not (folder/'nied.json').exists():
        data={};load_japan(Probe('nied'),data)
        write(folder/'nied.json',data['nied'])
    def load(path,raw=False):
        time.sleep(1.8)
        return get(path,text=raw,timeout=22,attempts=2,size=5000000 if raw else 12000000)
    for key,wanted in read(folder/'finite.json').items():
        if not '2000'<=wanted['t']<'2010' or not ff.ID.fullmatch(key):continue
        dst=folder/'models'/(key+'.json')
        if dst.is_file():continue
        try:
            body=load(ff.DETAIL+key+'.geojson')
            record=ff.details(body,wanted)
            if record['updated']<wanted['updated']:raise ValueError('older event')
            write(dst,record)
            ff.add_traces(record,body,{},lambda m:load(ff.url(m,'moment_rate.mr'),True))
            write(dst,record)
            print(key,'verified',flush=True)
        except RateLimited:raise
        except Exception as e: print(key,type(e).__name__,str(e)[:100],flush=True)
if __name__=='__main__':collect()
