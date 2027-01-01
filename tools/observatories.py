"""Public position-series inventories and NOAA water observations.

The former give temporal bounds, not proof of a sample on a particular day.
The latter require the tsunami ID, the earthquake ID and the origin date.
Never infer an association from a shared place name or a coastal distance.
"""
from __future__ import annotations
from collections import defaultdict,Counter
from datetime import date
import hashlib,math,re,time

from catalogue import DATA,get,now,iso,pack,write,read,jsonlines,save,RateLimited
from ocean import BASE
import sea_level

FOLDER=DATA/'observations'
NGL='https://geodesy.unr.edu/NGLStationPages/'
STREAMS=('DataHoldings','DataHoldingsRapid24hr','DataHoldingsRapid5min')
RUNUPS=BASE+'tsunamis/runups'
# NCEI 26959 uses -1. Keep the provider's code, but never infer a sensor.
KINDS=(-1,0,1,2,3,4,5,7,8,9,10)
STATION=re.compile('[0-9A-Z_]{4}')
START='2000-01-01'

def holdings(body,minimum=1):
    header,*raw=body.splitlines()
    if header.split()[:11]!='Sta Lat(deg) Long(deg) Hgt(m) X(m) Y(m) Z(m) Dtbeg Dtend Dtmod NumSol'.split():
        raise ValueError('NGL column mismatch')
    out={}
    for line in raw:
        if not line.strip():continue
        v=line.split()
        name,lat,lon=v[0],float(v[1]),float(v[2])
        lo,hi,n=date.fromisoformat(v[7]),date.fromisoformat(v[8]),int(v[10])
        if (not STATION.fullmatch(name) or name in out or not -90<=lat<=90 or
            not -180<=lon<=360 or not 1<=n<=(hi-lo).days+1):
            raise ValueError('Invalid NGL station or coverage')
        if v[8]<START:continue
        out[name]=[lat,round(lon if lon<=180 else lon-360,6),lo.isoformat(),hi.isoformat(),n]
    if len(out)<minimum:raise ValueError('Short NGL station inventory')
    return out

def positions(daily,rapid,fast):
    out=[]
    for key in sorted(daily.keys()|rapid.keys()|fast.keys()):
        row=[v.get(key) for v in (daily,rapid,fast)]
        base=next(r for r in row if r)
        # A reused identifier or relocated station must not inherit the
        # history of a different site. Keep separate inventories on conflict.
        if any(v and max(abs(v[0]-base[0]),abs(v[1]-base[1]))>.002 for v in row):
            raise ValueError('NGL station location conflict')
        out.append([key,*base[:2],*(v[2:] if v else None for v in row)])
    return out

def update_stations(probe,result):
    tables=[]
    for stream,minimum in zip(STREAMS,(17000,3000,3000)):
        if tables:time.sleep(1.2)
        table=holdings(get(NGL+stream+'.txt',text=True,size=7_000_000,timeout=24,attempts=2),minimum)
        tables.append(table)
    rows=positions(*tables)
    previous=list(jsonlines(FOLDER/'ngl.jsonl'))
    if previous:
        for i in [3,4,5]:
            if sum(bool(r[i])for r in rows)<.82*sum(bool(r[i])for r in previous):
                raise ValueError('Short NGL series inventory')
            if max(r[i][1]for r in rows if r[i])<max(r[i][1]for r in previous if r[i]):
                raise ValueError('Older NGL inventory')
    result['ngl']=rows
    probe.accept([],len(rows))

def bounded(v,lo,hi):
    if v is None:return
    if type(v) not in (float,int) or not lo<=v<=hi:raise ValueError('Bad observation value')
    return v

def clean(v):
    return ' '.join((v or '').split())[:150]

def observation(p):
    if (p.get('publish') is not True or p.get('doubtful')!='n' or
        p.get('sourceEventValidity') not in (3,4) or p.get('sourceCauseCode')not in (1,2,3)
        or not p.get('earthquakeEventId')):return
    stamp=date(p['year'],p['month'],p['day']).isoformat()
    ids=[p['tsunamiEventId'],p['earthquakeEventId'],p['id']]
    if stamp<START or any(type(i)is not int or i<=0 for i in ids):raise ValueError('Bad observation identifier')
    kind=p.get('typeMeasurementId')or 0
    if kind not in KINDS:raise ValueError('Unknown NOAA measurement')
    # No placeholder zeroes for missing heights, distances or travel times.
    h=bounded(p.get('runupHt'),0,1000)
    x=bounded(p.get('runupHoriz'),0,1_000_000)
    lat=bounded(p.get('latitude'),-90,90)
    lon=bounded(p.get('longitude'),-180,180)
    km=bounded(p.get('distFromSource'),0,22000)
    travel=None
    if 'travHours'in p and 'travMins'in p:
        travel=bounded(p['travHours'],0,720)*60+bounded(p['travMins'],0,59)
    return [stamp,*ids,p['sourceEventValidity'],p['sourceCauseCode'],kind,lat,lon,h,x,
            round(km,3)if km is not None else None,travel,clean(p.get('locationName')),
            clean(p.get('area')),clean(p.get('country'))]

def validate_pages(loader,lo,hi):
    total=None;result=[];seen=set()
    for page in range(1,161):
        packet=loader(page)
        if total is None:total=packet['totalItems']
        if (type(total)is not int or total<0 or packet.get('page')!=page or
            packet.get('totalItems')!=total or packet.get('itemsPerPage')!=200 or
            packet.get('totalPages')!=math.ceil(total/200) or
            len(packet['items'])!=min(200,total-len(seen))):
            raise ValueError('NOAA page count mismatch')
        for p in packet['items']:
            if p['id']in seen or not lo<=p['year']<=hi:
                raise ValueError('Repeated or out-of-window NOAA record')
            seen.add(p['id'])
            item=observation(p)
            if item:result.append(item)
        if len(seen)==total:return result,total
    raise ValueError('NOAA page budget')

def update_water(probe,result):
    # Two recent years plus the least recently checked historical year.
    # An incomplete year is never written, other years can still progress.
    prior=read(FOLDER/'water-checks.json',{})
    when=dict(prior)
    current=now().year
    revisit=min(range(2000,current-1),key=lambda v:when.get(str(v),{}).get('at',''))
    grouped=defaultdict(list)
    for row in jsonlines(FOLDER/'water.jsonl'):grouped[int(row[0][:4])].append(row)
    deadline=time.monotonic()+202
    for y in (current,current-1,revisit):
        def load(page):
            if time.monotonic()>deadline:raise TimeoutError('NOAA year budget')
            time.sleep(1.6)
            return get(RUNUPS,dict(sourceMinYear=y,sourceMaxYear=y,itemsPerPage=200,page=page),
                       timeout=22,attempts=2,size=1800000)
        try:
            subset,count=validate_pages(load,y,y)
            previous=grouped[y]
            if (previous and not subset)or len(subset)<len(previous)*.9:
                raise ValueError('Unexpected NOAA inventory loss')
            others={v[3]for tag,rows in grouped.items() if tag!=y for v in rows}
            if any(v[3]in others for v in subset):raise ValueError('Moved NOAA record')
        except (RateLimited,TimeoutError)as exc:
            probe.issue(exc);break
        except Exception as exc:
            probe.issue(exc);continue
        grouped[y]=subset
        when[str(y)]={'at':iso(now()),'raw':count,'eligible':len(subset)}
        probe.accept([],count)
    if when!=prior:
        result['water']=sorted(row for rows in grouped.values() for row in rows)
        result['water-checks']=when

def commit(result):
    for name in ('ngl','water'):
        if name in result:save(FOLDER/(name+'.jsonl'),result[name])
    if 'water-checks'in result:write(FOLDER/'water-checks.json',result['water-checks'])

def link(water,events):
    valid=defaultdict(list)
    for e in events:
        if e.get('wave')and e.get('ncei'):valid[e['wave']['id']].append(e)
    grouped=defaultdict(list)
    for r in water:
        day,tsunami,earthquake,_,quality=r[:5]
        matches=valid.get(tsunami,[])
        if len(matches)!=1:continue
        e=matches[0]
        if (e['ncei']==earthquake and e['t'][:10]==day and
            e['wave']['valid']==quality and quality in (3,4)):grouped[tsunami].append(r)
    return grouped

def generate(events,put):
    ngl=list(jsonlines(FOLDER/'ngl.jsonl'))
    water=list(jsonlines(FOLDER/'water.jsonl'))
    checks=read(FOLDER/'water-checks.json',{})
    indexed=link(water,events)
    def store(slug,rows):
        key=hashlib.sha256(pack(rows).encode()).hexdigest()[:14]
        put(f'observations/{slug}-{key}.json',dict(id=slug,key=key,rows=rows))
        return {'key':key,'count':len(rows)}
    gnss=store('ngl',ngl)
    for name,i in [('final',3),('rapid',4),('five',5)]:
        spans=[v[i]for v in ngl if v[i]]
        gnss[name]={'count':len(spans),'through':max((v[1]for v in spans),default='')}
    ts={str(k):store(str(k),v)for k,v in indexed.items()}
    summary={'events':len(indexed),'count':sum(map(len,indexed.values())),
             'raw':sum(d['raw']for d in checks.values()),'eligible':len(water),
             'types':dict(Counter(str(v[6])for rows in indexed.values()for v in rows))}
    return {'ngl':gnss,'water':summary,'byTsunami':ts,**sea_level.generate(events,store)}


def validate(events,meta,root):
    def compare(path,d):
        if read(root/path)!=d:raise ValueError('Unexpected observation payload: '+path)
    expected=generate(events,compare)
    if expected!=meta:raise ValueError('Inconsistent observation totals')
    checks=read(FOLDER/'water-checks.json')
    stations=list(jsonlines(FOLDER/'ngl.jsonl'))
    if len(stations)<17000 or len({v[0] for v in stations})!=len(stations):
        raise ValueError('Invalid NGL inventory size')
    for key,lat,lon,*spans in stations:
        if not STATION.fullmatch(key) or not -90<=lat<=90 or not -180<=lon<=180 or not any(spans) or len(spans)!=3:
            raise ValueError('Invalid GNSS station')
        for span in filter(bool,spans):
            lo,hi,days=span
            if not 1<=days<=(date.fromisoformat(hi)-date.fromisoformat(lo)).days+1:
                raise ValueError('Invalid GNSS coverage')
    waves=list(jsonlines(FOLDER/'water.jsonl'))
    if len(waves)<10000 or len({r[3]for r in waves})!=len(waves):
        raise ValueError('Repeated or incomplete NOAA inventory')
    actual=Counter()
    for r in waves:
        if len(r)!=16 or r[4]not in (3,4) or r[5]not in (1,2,3) or r[6]not in KINDS:
            raise ValueError('Invalid measurement')
        if not all(isinstance(s,str) and len(s)<=150 for s in r[13:]):
            raise ValueError('Invalid place')
        for index,lo,hi in [(7,-90,90),(8,-180,180),(9,0,1000),(10,0,1_000_000),(11,0,22000),(12,0,43259)]:
            bounded(r[index],lo,hi)
        actual[str(date.fromisoformat(r[0]).year)]+=1
    if any(count!=checks[y]['eligible']for y,count in actual.items()):
        raise ValueError('Inconsistent NOAA year')
    if any(v['eligible']!=actual[y] or v['raw']<v['eligible'] for y,v in checks.items()):
        raise ValueError('Invalid NOAA count')
    if len(expected['byTsunami'])<200:raise ValueError('Too few tsunami associations')
