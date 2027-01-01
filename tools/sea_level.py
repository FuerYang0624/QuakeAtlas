"""NOAA event studies and validated instrumental time-series inventories.

Only station identities, time bounds and provenance are retained locally.
Archived water-column residuals are not observations of tsunami amplitude.
"""
from __future__ import annotations
from collections import defaultdict
from datetime import datetime,date
from pathlib import Path
from html import unescape
import argparse,gzip,math,re,time
from fetch import DATA,read,write,get,iso,now,asdate

ROOT=DATA/'observations'
EVENTS=ROOT/'pmel.json'
SERIES=ROOT/'sea-level.json'
LAB='https://nctr.pmel.noaa.gov/'
PMEL=LAB+'database_devel.html'
DART='https://www.ngdc.noaa.gov/hazard/data/DART/'
# Directory -> USGS/ComCat solution ID, NCEI earthquake and tsunami ID.
# A directory may contain records affected by other nearby disturbances.
ARCHIVES={
 '20100112_haiti':('usp000h60h',8732,4622),
 '20100227_chile':('official20100227063411530_30',8872,4682),
 '20110311_honshu':('official20110311054624120_30',9799,5413),
 '20120411_Sumatra':('official20120411083836720_20',9879,5449),
 '20130206_Solomon':('usc000f1s0',9958,5476),
 '20150916_chile':('us20003k7a',10156,5590),
 '20210729_alaska':('ak0219neiszm',10559,5799),
 '20250729_kamchatka':('us6000qw60',10923,6044)
}
# These PMEL map labels use a local date or a different year from the
# origin in the text on the individual event page. Require the UTC text.
CORRECTIONS={'queencharlotte20121027':'2012-10-28','guerrero20140418':'2014-04-18'}
KEY=re.compile(r'[a-zA-Z][a-zA-Z0-9_-]{0,48}20[012]\d[01]\d[0-3]\d')
DIR=re.compile(r'20[012]\d[01]\d[0-3]\d_[a-zA-Z][a-zA-Z0-9_-]{1,44}')
ITEM=re.compile(r'^events\[(\d+)\]\s*=\s*\[\s*(-?[\d.]+),\s*(-?[\d.]+),\s*"([^"]+)",\s*"([^"]+)",\s*([\d.]+),\s*"<a href=\\"https://nctr\.pmel\.noaa\.gov/([a-zA-Z0-9_-]+)/?\\"',re.M)
LINK=re.compile(r'''(?i)\bhref\s*=\s*["']([^"']+)["']''')
FILE=re.compile(r'(?:dart(\d{5})_(?:\d{8}to\d{8}_)?(?:meter|resid)\.txt|DART(\d{5})_(?:meter|realT)\.web|(\d{5})_from_\d{8}_\d{6}\.txt|c(\d{7})_\d{8}to\d{8}(?:_resid)?\.txt)')
def yyyy(raw):
    return datetime.strptime(raw,'%Y%m%d').date().isoformat()

def pmel_index(body):
    result={}
    for match in ITEM.finditer(body):
        _,lat,lon,day,_,mag,key=match.groups()
        if not KEY.fullmatch(key):continue
        stamp=datetime.strptime(day,'%B %d, %Y').date().isoformat()
        if stamp<'2000-01-01':continue
        if key in result:raise ValueError('Duplicate PMEL location')
        result[key]=dict(day=stamp,lat=float(lat),lon=float(lon),m=float(mag))
    return result

def pmel_page(key,info,html):
    title=re.search(r'<title>(.*?)</title>',html,re.I|re.S)
    if not title or not re.search(r'(?i)tsunami',title[1]):raise ValueError('Unrecognised PMEL title')
    text=' '.join(unescape(re.sub(r'<[^>]+>',' ',html)).split())
    d=info['day']
    # Resolve a known calendar disagreement only using a time on the source page.
    origin=re.search(r'\b(20\d\d-\d\d-\d\d)[ T]+(\d\d:\d\d:\d\d)\s*\(?(?:UTC|GMT)',text)
    if key in CORRECTIONS:
        if not origin or origin[1]!=CORRECTIONS[key]:raise ValueError('Expected PMEL date evidence')
    if origin and origin[1]!=d and key not in CORRECTIONS:raise ValueError('PMEL map and report disagree')
    if abs((date.fromisoformat(yyyy(key[-8:]))-date.fromisoformat(d)).days)>1 and key not in CORRECTIONS:
        raise ValueError('Unresolved PMEL directory date')
    row=info.copy()
    if origin:row['utc']=origin[1]+'T'+origin[2]+'Z'
    elif (time_part:=re.search(r'\b(\d\d:\d\d:\d\d)(?:\.\d+)?\s*\(?(?:UTC|GMT)',text)):
        row['utc']=d+'T'+time_part[1]+'Z'
    elif not re.search(r'\b'+d[:4]+r'\b',unescape(title[1])):
        raise ValueError('Missing PMEL event year')
    return row

def distance_km(a,e):
    x,y,p,q=map(math.radians,(a['lat'],a['lon'],e['lat'],e['lon']))
    u=math.sin((x-p)/2)**2+math.cos(x)*math.cos(p)*math.sin((y-q)/2)**2
    return 12742*math.asin(min(1,math.sqrt(max(u,0))))

def event_links(pages,events):
    """Require a unique spatial and time match, a magnitude and a confirmed NCEI pair."""
    byday=defaultdict(list)
    for e in events:byday[e['t'][:10]].append(e)
    grouped=defaultdict(list)
    for key,row in pages.items():
        if not KEY.fullmatch(key) or not -90<=row['lat']<=90 or not -180<=row['lon']<=180 or not 4<=row['m']<=10:
            raise ValueError('Invalid PMEL entry')
        d=row.get('utc',row['day'])[:10]
        if key in CORRECTIONS and d!=CORRECTIONS[key]:raise ValueError('Unverified PMEL date correction')
        if d!=row['day'] and key not in CORRECTIONS:raise ValueError('PMEL day mismatch')
        candidates=[e for e in byday[d] if abs(e['m']-row['m'])<=.35 and distance_km(row,e)<=55
                    and (not row.get('utc') or abs((asdate(e['t'])-asdate(row['utc'])).total_seconds())<=90)]
        if len(candidates)!=1:continue
        e=candidates[0]
        if e.get('ncei') and e.get('wave',{}).get('id') and e['wave'].get('valid')in (3,4):
            grouped[str(e['wave']['id'])].append(key)
    return {k:v[0]for k,v in grouped.items()if len(v)==1}

def directories(html):
    return sorted({s[:-1] for s in LINK.findall(html) if s.endswith('/') and DIR.fullmatch(s[:-1])})
def file_names(html):
    return sorted({s for s in LINK.findall(html) if FILE.fullmatch(s)})
def code(file):
    m=FILE.fullmatch(file)
    if not m:raise ValueError('Unexpected NOAA file name')
    return next(s for s in m.groups()if s)

def inspect(directory,file,body):
    """Read calendar columns, not Julian-day offsets or the dates in filenames."""
    if not DIR.fullmatch(directory):raise ValueError('Unsafe archive name')
    station=code(file)
    start=end=None
    n=missing=duplicate=0
    width=10 if len(station)==7 else 11
    for line in body.splitlines():
        cols=line.split()
        if not cols:continue
        if not cols[0][0].isdigit():
            if not n and file.endswith('.web') and cols[0] in ('Julian','day'):continue
            raise ValueError('Unexpected header in '+file)
        if len(cols)!=width:raise ValueError('Column mismatch in '+file)
        timestamp=datetime(*map(int,cols[1:7]))
        if end and timestamp<end:raise ValueError('Reversed timestamp')
        if end==timestamp:duplicate+=1
        if not start:start=timestamp
        end=timestamp;n+=1
        julian,raw,tide,residual=map(float,(cols[0],*cols[7:10]))
        if not all(math.isfinite(v) for v in (julian,raw,tide,residual)):raise ValueError('Non-finite values')
        if any(abs(v)>=9999 for v in (raw,tide,residual)):missing+=1
    if n-missing<2 or not start or start>=end or not start.date().isoformat()<=yyyy(directory[:8])<=end.date().isoformat():
        raise ValueError('Missing origin-day coverage in '+file)
    return [file,station,start.isoformat()+'Z',end.isoformat()+'Z',n,missing,duplicate]

def checked_files(directory,records):
    seen=set()
    for row in records:
        name,s,lo,hi,n,gap,dup=row
        if (code(name)!=s or name in seen or not all(type(x) is int for x in (n,gap,dup))
            or not lo.endswith('Z') or not hi.endswith('Z') or asdate(lo)>=asdate(hi)
            or not lo[:10]<=yyyy(directory[:8])<=hi[:10] or n<2 or gap<0 or n-gap<2 or not 0<=dup<n-1):
            raise ValueError('Unexpected NOAA archive record')
        seen.add(name)
    return seen

def bindings(archives,events):
    matched=defaultdict(list)
    for e in events:
        if e.get('wave')and e.get('ncei'):matched[e['wave']['id']].append(e)
    for directory,files in sorted(archives.items()):
        key,ncei,tid=ARCHIVES[directory]
        checked_files(directory,files)
        if len(matched[tid])!=1 or not files:continue
        e=matched[tid][0]
        if (e['ncei']==ncei and e['wave']['valid'] in (3,4) and e['t'][:10]==yyyy(directory[:8])
                and e.get('solutions',{}).get('usgs',{}).get('id')==key):
            yield e,directory,files

def update_pages(probe,out):
    """Read the PMEL event table, then verify individual UTC origins before saving."""
    existing=read(EVENTS,{})
    index=pmel_index(get(PMEL,text=True,timeout=18,attempts=1,size=2_000_000))
    if not existing.keys()<=index.keys() or len(index)<40:raise ValueError('Incomplete PMEL event index')
    probe.accept([],len(index))
    pending=[key for key,r in index.items()if key not in existing or any(v!=existing[key].get(k)for k,v in r.items())]
    for key in sorted(pending,key=lambda k:k[-8:],reverse=True)[:4]:
        time.sleep(2)
        page=get(LAB+key+'/',text=True,timeout=15,attempts=1,size=2_000_000)
        row=pmel_page(key,index[key],page)
        if not row.get('utc'):raise ValueError('Missing time in PMEL event page')
        event_links({key:row},[])
        existing[key]=row
        probe.accept([],0)
    if pending:out['pmel']=existing
    if len(pending)>4:probe.issue('pending event pages')

def update_files(probe,out):
    """Bounded incremental checks. Do not reuse a station or infer an event from its name."""
    existing=read(SERIES,{})
    directories_seen=set(directories(get(DART,text=True,timeout=23,attempts=2,size=1_500_000)))
    if not set(ARCHIVES)<=directories_seen:raise ValueError('Incomplete DART directory')
    probe.accept([],len(directories_seen))
    # 2022 Hunga Tonga is a volcanic eruption, not a seismic source.
    pending=sorted(directories_seen-set(ARCHIVES)-{'20220115_tonga'})
    if pending:
        probe.queries.extend('New NOAA directory: '+v for v in pending[:6])
        probe.issue('unverified tsunami directory')
    checks=probe.previous.get('periods',{})
    # Rotate one event at a time. Advance on a successful listing only.
    selected=min(ARCHIVES,key=lambda v:(checks.get(v,''),-int(v[:8])))
    time.sleep(2)
    names=file_names(get(DART+selected+'/',text=True,timeout=23,attempts=2,size=1_800_000))
    stored=existing.get(selected,[])
    keys=checked_files(selected,stored)
    if not names or not keys<=set(names):raise ValueError('Incomplete station listing')
    probe.accept([],len(names))
    upcoming=sorted(set(names)-keys)
    additions=[]
    for name in upcoming[:3]:
        time.sleep(3)
        body=get(DART+selected+'/'+name,text=True,timeout=23,attempts=1,size=12_000_000)
        additions.append(inspect(selected,name,body))
        probe.accept([],0)
    if additions:
        existing[selected]=sorted(stored+additions)
        out['series']=existing
    if len(upcoming)>len(additions):probe.issue('pending time series')
    else:probe.periods={**checks,selected:iso(now())}

def commit(out):
    if 'pmel'in out:write(EVENTS,out['pmel'])
    if 'series'in out:write(SERIES,out['series'])

def generate(events,store):
    pages=read(EVENTS)
    archives=read(SERIES)
    if (set(archives)!=set(ARCHIVES) or len(pages)<49 or
        any(set(v)!={'day','lat','lon','m','utc'} or not v['utc'].endswith('Z') for v in pages.values())):
        raise ValueError('Incomplete NOAA reports')
    links=event_links(pages,events)
    series={};total=stations=0
    for e,directory,rows in bindings(archives,events):
        tid=str(e['wave']['id'])
        item=store('series-'+tid,rows)
        item.update(directory=directory,earthquake=e['ncei'],date=e['t'][:10],
                    offshore=len({r[1]for r in rows if len(r[1])==5}),
                    coast=len({r[1]for r in rows if len(r[1])==7}))
        series[tid]=item
        total+=len(rows)
        stations+=item['offshore']+item['coast']
    if sum(map(len,archives.values()))<296:raise ValueError('Incomplete time series')
    return dict(reports=links,bySeries=series,series=dict(stations=stations,count=total,events=len(series)))

def from_cache(pm,folder):
    """Validate dated snapshots from the public event and station directories."""
    index=pmel_index((pm/'index.txt').read_text())
    pages={k:pmel_page(k,info,(pm/(k+'.html')).read_text())for k,info in index.items()}
    if len(pages)<49 or not all(p.get('utc')for p in pages.values()):raise ValueError('Missing PMEL origin')
    event_links(pages,[])
    archives={}
    for directory in ARCHIVES:
        paths=folder/directory
        files=file_names((paths/'folder.html').read_text())
        if not files:raise ValueError('No data files '+directory)
        archives[directory]=[inspect(directory,name,gzip.decompress((paths/(name+'.gz')).read_bytes()).decode())for name in files]
    return dict(pmel=pages,series=archives)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description='Recheck archived NOAA station files and PMEL event pages.')
    ap.add_argument('--pmel',type=Path,required=True)
    ap.add_argument('--stations',type=Path,required=True)
    ap.add_argument('--publish',action='store_true')
    opts=ap.parse_args()
    out=from_cache(opts.pmel,opts.stations)
    print('PMEL',len(out['pmel']),'NOAA station files',sum(map(len,out['series'].values())))
    if opts.publish:commit(out)
