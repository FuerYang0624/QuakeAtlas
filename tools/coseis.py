"""JPL ARIA COSEIS catalogue. Keep frames distinct from earthquake origins.

A product can span a sequence. The source's contributing_events, not the
folder label or the nearest epicentre, determine where each frame appears.
"""
from __future__ import annotations
from collections import Counter
from datetime import date
import math
import re
from catalogue import distance, seconds
from fetch import DATA, get, read, write, now

FILE=DATA/'observations'/'coseis.json'
ROOT='https://aria-share.jpl.nasa.gov/COSEIS-ONE_STOP_SHOP/'
CATALOG=ROOT+'catalog.json'
USGS='https://earthquake.usgs.gov/earthquakes/eventpage/'
FOLDERS={'archive':'HISTORIC_EVENTS','urgent':'URGENT_RESPONSE'}
ID=re.compile(r'[a-z]{2}[a-z0-9]{6,16}')
STAMP=re.compile(r'20\d\d-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z')
END=r'-\d{5}[EW]_\d{5}[NS]'
VERSION=r'-[a-f0-9]{4}-v\d+_\d+_\d+'
RADAR=re.compile(r'S1-COSEIS_SAR(_UR)?-([AD])-R-(\d{3})-tops-(\d{8})_(\d{8})-\d{6}'+END+'-PP'+VERSION)
OPTICAL=re.compile(r'S2-COSEIS_OPT-([a-z0-9]+)-(\d{8}T\d{6})-(\d{8})_(\d{8})'+END+VERSION)
ROLES=('mainshock','doublet partner','foreshock','aftershock')

def number(n,lo,hi):
    return type(n) in (int,float) and math.isfinite(n) and lo<=n<=hi

def origin(e):
    key=e['event_id']
    if not (ID.fullmatch(key) and e['usgs_url'].rstrip('/')==USGS+key and STAMP.fullmatch(e['time'])
            and e['time']>='2014-01' and number(e['latitude'],-90,90) and number(e['longitude'],-180,180)
            and number(e['magnitude'],3,10)):
        raise ValueError('Unexpected JPL origin')
    seconds(e['time'])
    return dict(t=e['time'],lat=e['latitude'],lon=e['longitude'],m=e['magnitude'])

def check_name(frame):
    name=frame['name'];code=frame['owner'];folder=frame['directory']
    if (not ID.fullmatch(code) or not re.fullmatch(r'20\d\d/m_\d{2}_[a-zA-Z0-9_]{1,165}_'+code,folder)
            or frame['release'] not in FOLDERS or not (RADAR.fullmatch(name) or OPTICAL.fullmatch(name))):
        raise ValueError('Invalid ARIA product path')
    return FOLDERS[frame['release']]+'/'+folder+'/'+name+'/'+name+'.nc'

def normalize(owner,release,kind,v,origins,sizes):
    name=v['name']
    _,yr,slug,_,_=v['path'].split('/')
    f=dict(owner=owner,name=name,directory=yr+'/'+slug,release=release)
    path=check_name(f)
    if yr!=origins[owner]['t'][:4] or v['path']!=path or v['url']!=ROOT+path:
        raise ValueError('Product URL differs from its USGS event and file ID')
    if n:=sizes.get(path):
        if type(n) is not int or n<1:raise ValueError('Invalid file size')
        f['bytes']=n
    if kind=='sar':
        a=RADAR.fullmatch(name)
        if not a or bool(a[1])!=(release=='urgent'):raise ValueError('Unknown S1 product')
        if not (v['orbit_direction']=={'A':'ascending','D':'descending'}[a[2]] and
                int(a[3])==v['track'] and 1<=v['track']<=175):
            raise ValueError('Orbit metadata disagree')
        post,pre=(date.fromisoformat(a[j]).isoformat()for j in (4,5))
        if (pre,post)!=(v['pre_date'],v['post_date']):raise ValueError('Acquisition date mismatch')
        f.update(track=v['track'],orbit=a[2])
        preview=v.get('browse_url')
        if preview:
            if preview!=ROOT+path[:-2]+'png':raise ValueError('Invalid preview path')
            f['preview']=True
    elif kind=='optical':
        a=OPTICAL.fullmatch(name)
        if not a or a[1]!=owner:raise ValueError('Optical product owner mismatch')
        pre,left=v['pre_dates']
        right,post=v['post_dates']
        for dt in (pre,left,right,post):
            if date.fromisoformat(dt).isoformat()!=dt:raise ValueError('Invalid optical window')
        if not (pre<=left<=right<=post and pre.replace('-','')==a[4] and post.replace('-','')==a[3]
                and number(v['resolution_m'],1,1000)):
            raise ValueError('Optical date range or resolution disagree')
        f.update(optical=[left,right],resolution=v['resolution_m'])
    else:raise ValueError('Unrecognized COSEIS product kind')
    if pre>=post:raise ValueError('Invalid imaging window')
    f.update(pre=pre,post=post)
    roles={}
    for item in v['contributing_events']:
        key=item['event_id'];role=item['role']
        if key not in origins or key in roles or role not in ROLES:
            raise ValueError('Unknown or duplicate event within frame')
        if not pre<=origins[key]['t'][:10]<=post:raise ValueError('Event falls outside observation window')
        roles[key]=role
    if owner not in roles or list(roles.values()).count('mainshock')!=1:
        raise ValueError('No unambiguous frame association')
    f['roles']=dict(sorted(roles.items(),key=lambda kv:(origins[kv[0]]['t'],kv[0])))
    return f

def parse(raw,sizes=None):
    if raw.get('base_url')!=ROOT or raw.get('schema_version')!='1.0.0' or not STAMP.fullmatch(raw['updated']):
        raise ValueError('Unrecognized JPL catalogue version')
    if seconds(raw['updated'])>int(now().timestamp())+86400:raise ValueError('Future catalogue')
    rows=raw['events']
    origins={e['event_id']:origin(e)for e in rows}
    if not origins or len(rows)!=len(origins):raise ValueError('Duplicate or empty JPL origins')
    frames={}
    for e in rows:
        for release,groups in e.get('products',{}).items():
            for kind,series in groups.items():
                for v in series:
                    f=normalize(e['event_id'],release,kind,v,origins,sizes or {})
                    if f['name']in frames:raise ValueError('Duplicate JPL product')
                    frames[f['name']]=f
    covered={i for f in frames.values() for i in f['roles']}
    if not covered:raise ValueError('Empty COSEIS inventory')
    return dict(updated=raw['updated'],origins={i:origins[i] for i in sorted(covered)},
                frames=[frames[n]for n in sorted(frames)])

def update(probe,result):
    old=read(FILE,{})
    sizes={check_name(f):f['bytes']for f in old.get('frames',[])if 'bytes'in f}
    raw=get(CATALOG,size=13_000_000,timeout=42,attempts=2)
    new=parse(raw,sizes)
    if new['updated']<old.get('updated','') or len(new['frames'])<.98*len(old.get('frames',[])):
        raise ValueError('Suspect incomplete or stale JPL response')
    result['coseis']=new
    probe.accept([],len(new['frames']))

def commit(result):
    if 'coseis'in result:write(FILE,result['coseis'])

def matches(s,r):
    return (abs(seconds(s['t'])-seconds(r['t']))<=12 and distance(s,r)<=35 and abs(s['m']-r['m'])<=.6)

def promote(events,candidates,inventory):
    """Assign stable IDs only when a published product cites a checked agency ID."""
    current=max((e['id']for e in events),default=0)
    origins=inventory.get('origins',{})
    used={i for f in inventory.get('frames',[])for i in f['roles']}
    taken={e['solutions']['usgs']['id'] for e in events if e['solutions'].get('usgs')}
    for v in sorted(candidates,key=lambda e:(e['t'],e['lon'])):
        if v.get('id') or v['t']<'2010':continue
        s=v['solutions'].get('usgs')
        if not s or s['id']in taken or s['id']not in used or not matches(s,origins[s['id']]):continue
        current+=1
        taken.add(s['id'])
        v.update(id=current,viaCoseis=True)
        events.append(v)

def generate(events,by):
    table=read(FILE,{})
    sources=table.get('origins',{})
    frames=table.get('frames',[])
    related={s['id']:v['id'] for v in events if (s:=v['solutions'].get('usgs'))
             and s['id'] in sources and matches(s,sources[s['id']])}
    count=Counter();seen=set();coverage=set()
    for f in frames:
        if f['name']in seen:raise ValueError('Repeated COSEIS file')
        check_name(f)
        seen.add(f['name'])
        if f['owner'] not in related:continue
        shared=[]
        for i,role in f['roles'].items():
            if i not in related:continue
            if role not in ROLES or not f['pre']<=sources[i]['t'][:10]<=f['post']:
                raise ValueError('Inconsistent COSEIS contributor')
            shared.append([related[i],role])
        row={k:v for k,v in f.items()if k not in ('roles','owner')}
        row['shared']=shared
        row['total']=len(f['roles'])
        for i,_ in shared:
            by.setdefault(i,{}).setdefault('coseis',[]).append(row)
            coverage.add(i)
        count['optical' if 'optical'in f else 'radar']+=1
        if row['total']>1:count['shared']+=1
        if f['release']=='urgent':count['urgent']+=1
    return dict(indexed=len(frames),matched=count['optical']+count['radar'],events=len(coverage),
                radar=count['radar'],optical=count['optical'],urgent=count['urgent'],shared=count['shared'],
                updated=table.get('updated',''))
