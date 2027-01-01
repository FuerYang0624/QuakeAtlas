"""Public ESM 3.0 event & station inventories, doi:10.13127/esm.3.

Keep aggregate station counts only. Do not infer the availability of any
particular waveform, processing level, record component or access licence.
"""
from __future__ import annotations
from collections import Counter, defaultdict
import csv, re, time
from catalogue import seconds, distance
from fetch import DATA, get, now, read, write, iso, RateLimited

FILE=DATA/'observations'/'esm.json'
HOST='https://esm-db.eu'
EVENT=HOST+'/fdsnws/event/1/query'
TABLE=HOST+'/esmws/flatfile/1/query'
FIELDS='ESM_event_id,network_code,station_code,st_latitude,st_longitude'
COLUMNS='ev_id|origin_time|latitude|longitude|depth_km|origin_ref_abbr|mag_value|mag_type_code|mag_ref_abbr|event_name'
CODE=re.compile(r'(?:[A-Z]{2,5}-[A-Za-z0-9_]{3,30}(?:-\d{4})?|IR\d{12})')
NETWORK=re.compile(r'[A-Za-z0-9_]{1,8}')

def valid(v):
    return (CODE.fullmatch(v['id']) and re.fullmatch(r'20\d\d-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z',v['t'])
            and v['t']>='2000-01' and -90<=v['lat']<=90 and -180<=v['lon']<=180 and 0<v['m']<10
            and v['scale'] in ('m','mw','ms','md','ml','mb'))

def origins(body,year):
    lines=(body or '').strip().splitlines()
    if not lines or lines[0]!=COLUMNS:raise ValueError('Invalid ESM header')
    results={}
    for row in csv.reader(lines[1:],delimiter='|'):
        if not row:continue
        if len(row)!=10:raise ValueError('Malformed ESM row')
        code,t,lat,lon,_,_,m,scale,_,_=row
        v=dict(id=code,t=t.removesuffix('Z')+'Z',lat=float(lat),lon=float(lon),m=float(m),scale=scale.lower())
        if not valid(v) or not t.startswith(f'{year}-') or code in results:
            raise ValueError('Invalid ESM origin')
        seconds(v['t'])
        results[code]=v
    return results

def station_table(body,ids):
    lines=(body or '').strip().splitlines()
    if not lines or lines[0].lower()!=FIELDS.lower().replace(',',';'):
        raise ValueError('Invalid ESM flatfile')
    found={i:set() for i in ids}
    counts=Counter()
    for row in csv.reader(lines[1:],delimiter=';'):
        if not row:continue
        i,net,station,lat,lon=row
        if (i not in found or not NETWORK.fullmatch(net) or not re.fullmatch(r'[\w-]{1,12}',station,re.ASCII)
                or not -90<=float(lat)<=90 or not -180<=float(lon)<=180):
            raise ValueError('Invalid ESM event or station')
        counts[i]+=1
        found[i].add((net,station))
    return {i:dict(records=counts[i],networks=dict(sorted(Counter(n for n,_ in rows).items())))
            for i,rows in found.items() if rows}

def match(events,available):
    # Require agreement in both directions. Spatiotemporal conflicts in
    # doublets can put the time of one shock near the position of another.
    by_minute=defaultdict(list)
    for e in events:
        by_minute[seconds(e['t'])//60].append(e)
    pairs=defaultdict(list)
    for r in available:
        if not valid(r):raise ValueError('Invalid ESM entry')
        t=seconds(r['t'])
        ids=[e['id'] for m in range(t//60-1,t//60+2) for e in by_minute[m]
             if abs(t-seconds(e['t']))<=12 and abs(r['m']-e['m'])<=0.600001 and distance(e,r)<=35]
        if len(ids)==1:pairs[ids[0]].append(r)
    return {k:v[0] for k,v in pairs.items() if len(v)==1}

def update(probe,result,events,deep=False):
    stamp=now()
    prev=probe.previous.get('priority',{})
    old={v['id']:v for v in read(FILE,[])}
    # The recent catalogue is small. Revisit each historical year in
    # rotation as regional agencies add older records and station data.
    yr=stamp.year
    past=prev.get('year',yr-1)
    if not 2000<=past<yr:past=yr-1
    years=[yr]+([past] if deep else [])
    cursor=dict(prev)
    for y in years:
        if y!=yr:time.sleep(2.8)
        try:
            data=get(EVENT,dict(starttime=f'{y}-01-01T00:00:00',endtime=f'{y}-12-31T23:59:59',
                              minmagnitude=4.6,format='text'),text=True,timeout=30,attempts=1,size=4_000_000)
            if not data and stamp.month==1 and y==yr:
                probe.accept([],0)
                continue
            all_rows=origins(data,y)
            if not all_rows:raise ValueError('Empty ESM year')
            candidates=list(match(events,all_rows.values()).values())
            candidates.sort(key=lambda r:r['t'],reverse=True)
            start=0 if y==yr else prev.get('offset',0)
            if start>=len(candidates):start=0
            # Refresh recent stations and round-robin older tables. Avoid
            # starvation of missing records when later events are added.
            if y==yr:
                j=prev.get('recent',0)
                if j<0 or j>=max(0,len(candidates)-4):j=0
                batch=candidates[:4]+candidates[4+j:14+j]
            else:batch=candidates[start:start+14]
            if batch:
                ids=[v['id']for v in batch]
                time.sleep(2.8)
                rows=station_table(get(TABLE,{'eventid':','.join(ids),'include-fields':FIELDS},
                                       text=True,attempts=1,timeout=42,size=4_000_000),ids)
                for r in batch:
                    i=r['id']
                    if i in rows:
                        new={**r,**rows[i]}
                        if i in old and (abs(seconds(old[i]['t'])-seconds(r['t']))>12 or distance(old[i],r)>35):
                            raise ValueError('Changed ESM identity')
                        if i not in old or new!={k:v for k,v in old[i].items()if k!='checked'}:
                            old[i]=dict(new,checked=iso(stamp))
                    elif i in old:probe.issue('ESM station table unavailable')
                probe.accept([],len(rows))
            else:probe.accept([],0)
            if y==yr:cursor['recent']=j+10 if len(candidates)>14 else 0
            elif start+len(batch)<len(candidates):cursor.update(year=y,offset=start+len(batch))
            else:cursor.update(year=y-1 if y>2000 else yr-1,offset=0)
        except RateLimited as exc:
            probe.issue(exc)
            break
        except Exception as exc:
            probe.issue(exc)
    probe.priority=cursor
    if old:result['esm']=[old[i] for i in sorted(old)]

def commit(result):
    if 'esm'in result:write(FILE,result['esm'])

def generate(events,by):
    rows=read(FILE,[])
    if len({r['id']for r in rows})!=len(rows):raise ValueError('Duplicate ESM event')
    pairs=match(events,rows)
    total=0
    for e,r in pairs.items():
        counts=r['networks']
        stations=sum(counts.values())
        seconds(r['checked'])
        if (not counts or any(not NETWORK.fullmatch(net) or type(n)!=int or n<=0 for net,n in counts.items())
                or not stations<=r['records']<=100000):
            raise ValueError('Invalid ESM networks')
        by.setdefault(e,{})['esm']={**r,'stations':stations}
        total+=stations
    return dict(indexed=len(rows),matched=len(pairs),stations=total,
                records=sum(v['records'] for v in pairs.values()))
