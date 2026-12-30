"""Agency releases linked by documented case and UTC origin, never by proximity.

GSI landing pages describe download terms. Index those pages, not the data.
The ARIA response archive also contains damage, flood and COSEIS files.
Retain a bounded inventory of geodetic files and links to the originals.
"""
from __future__ import annotations

import re
import time
from collections import Counter
from html.parser import HTMLParser
from xml.etree import ElementTree as ET

import coseis
from fetch import CONFIG, DATA, RateLimited, get, read, write

SPEC=CONFIG/'geodetic-sources.json'
GSI='https://research-opendata.gsi.go.jp/'
ARIA='https://aria-share.jpl.nasa.gov/'
# The public S3 listing URL used by the ARIA-share directory browser.
LISTING='https://d1z62tir4fw0q0.cloudfront.net/'
SOURCES={'gsi':('日本国土地理院 · 形变与震源模型',GSI+'opendata.html'),
         'aria':('NASA JPL · ARIA 应急观测档案',ARIA)}
FILES={k:DATA/'observations'/(k+'.json') for k in SOURCES}
CODE=re.compile(r'20\d\d-\d{3}-[A-Z]')
LANDING=re.compile(r'(?:\./)?tech_data/(20\d\d-\d{3}-[A-Z])/\1-lp\.html')
PREFIX=re.compile(r'20\d{4}(?:\d\d)?[-_][a-z0-9+._-]{1,120}/',re.I)
SAFE=re.compile(r'[A-Za-z0-9][A-Za-z0-9_+ .-]{0,205}')
HAZARD=re.compile(r'damage|dpm|infrastructure|liquefaction|proxy|landslide|flood|dist-hls|veg-anom|coseis[_-]|(?:^|/)test/',re.I)
EXT=re.compile(r'\.(?:tiff?|zip|nc|grd|kmz|h5|kml|mat|unw|geojson|txt|dat|tar\.gz|tseries|pdf|geo|vrt|md)$',re.I)
DOC=re.compile(r'(?:readme|caption|legend|citation|tutorial|description|license|terms[_ -]of|\.pdf$|\.md$)',re.I)
# Re-checked collections with no named earthquake (volcanic / aseismic).
NOT_CASES={'2025-009-C','2025-010-C','2025-016-C','2025-084-O','2026-006-C','2025-021-C'}

class Index(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text=[]
        self.links=[]
        self.names={}
        self.current=None
    def handle_starttag(self,tag,attrs):
        if tag=='tr':self.current=[]
        if tag=='a':
            href=dict(attrs).get('href') or ''
            self.links.append(href)
            if self.current is not None and (m:=LANDING.fullmatch(href)):
                self.names[m[1]]=self.current
    def handle_data(self,data):
        self.text.append(data)
        if self.current is not None:self.current.append(data)
    def handle_endtag(self,tag):
        if tag=='tr':self.current=None

def html(raw):
    page=Index()
    page.feed(raw)
    page.close()
    return page

def catalog_gsi(raw):
    pages=html(raw).names
    if not pages:raise ValueError('Empty GSI collection')
    return sorted((k for k,v in pages.items() if k not in NOT_CASES and
                   re.search('地震|震源|断層|津波|[Ee]arthquake',' '.join(v))),reverse=True)

def gsi_page(code,raw,expected):
    if not CODE.fullmatch(code):raise ValueError('Unexpected GSI code')
    page=html(raw)
    links={v.removeprefix('./') for v in page.links}
    if code=='2025-085-S':
        if 'kumamoto_linearments.kml' not in links:raise ValueError('Missing GSI lineaments')
        return {'direct':False,'files':1}
    if 'download-e.html' not in links:raise ValueError('GSI terms page missing')
    ids=set(re.findall(r'10\.57499/research_\d{4}_\d{3}\b',' '.join(page.text).lower()))
    if expected.get('doi') and ids!={expected['doi']}:raise ValueError('GSI release ID changed')
    return {'direct':True}

def gsi_files(raw):
    names={s.removeprefix('./') for s in html(raw).links}
    n=sum(1 for f in names if f.startswith('data/') and '..' not in f and
          (EXT.search(f) or f.endswith(('.gz','.xyz','.csv'))) and not DOC.search(f)
          and not re.search('(?:term_of_use|description_ofmodel)',f,re.I))
    if not n:raise ValueError('Missing GSI file list')
    return n

def xml(raw,prefix):
    if '<!' in raw:raise ValueError('Unknown S3 listing markup')
    root=ET.fromstring(raw)
    if (root.tag.split('}')[-1]!='ListBucketResult' or root.findtext('{*}Name')!='aria-share'
            or root.findtext('{*}Prefix')!=prefix or root.findtext('{*}IsTruncated')!='false'):
        raise ValueError('Incomplete NASA ARIA listing')
    return root

def is_case(s):
    return bool(PREFIX.fullmatch(s) and '..' not in s and
                (s=='20140824-south_napa/' or re.search('eq|earthquake|tsunami',s,re.I)))

def catalog_aria(raw):
    names={n.text for n in xml(raw,'').findall('{*}CommonPrefixes/{*}Prefix') if n.text and is_case(n.text)}
    if not names:raise ValueError('Empty ARIA release index')
    return sorted(names,reverse=True)

def geodetic(path):
    if (not EXT.search(path) or HAZARD.search(path) or len(path)>500 or '..' in path or
            not all(SAFE.fullmatch(p) and p.strip()==p for p in path.split('/'))):
        return False
    # Preserve data and ancillary files in geodetic collections. Avoid, for
    # example, a general event press release unrelated to ground deformation.
    return bool(re.search(r'(?i)srl-data_mine/|displacement|interferogram|offset|gnss|gps|insar|(?:sar|s1)[_-]ifg|\.tseries$',path))

def archive(prefix,files):
    if not is_case(prefix):raise ValueError('Invalid ARIA prefix')
    clean={}
    frames=set()
    for name,n in sorted(files.items()):
        if type(n)!=int or n<0:raise ValueError('Unexpected object size')
        if n==0:continue
        if name.endswith('.nc') and ('-COSEIS_' in name):
            frame=name.rsplit('/',1)[-1][:-3]
            if coseis.RADAR.fullmatch(frame) or coseis.OPTICAL.fullmatch(frame):frames.add(frame)
        elif geodetic(name):clean[name]=n
    return {'files':clean,'frames':sorted(frames)}

def aria_page(prefix,raw):
    files={}
    for entry in xml(raw,prefix).findall('{*}Contents'):
        key=entry.findtext('{*}Key')
        if not key.startswith(prefix) or key[len(prefix):]in files:raise ValueError('ARIA object mismatch')
        files[key[len(prefix):]]=int(entry.findtext('{*}Size'))
    if not files:raise ValueError('No ARIA objects')
    return archive(prefix,files)

def refresh(probe,result,deep):
    key=probe.key
    previous=read(FILES[key],{})
    specs=read(SPEC)[key]
    pages=dict(previous.get('pages',{}))
    def fetch(url,params=None):
        return get(url,params,text=True,timeout=18,attempts=1,size=2_000_000)
    if key=='aria':codes=catalog_aria(fetch(LISTING,{'delimiter':'/'}))
    else:codes=catalog_gsi(fetch(SOURCES[key][1]))
    if not specs.keys()<=set(codes) or len(codes)<.95*len(previous.get('catalog',[])):
        raise ValueError('Agency no longer lists a checked event')
    # GSI does not require republishing the files. A new unlabeled event goes
    # to a public source queue until the publication and event can be verified.
    selected=[c for c in codes if key=='aria' or c in specs]
    available=sorted(selected,key=lambda c:c in pages)
    probe.accept([],len(codes))
    for code in probe.batches(available,(5 if key=='aria' else 3) if deep else 2,lambda c:c):
        try:
            time.sleep(2)
            if key=='aria':
                latest=aria_page(code,fetch(LISTING,{'prefix':code}))
                if len(latest['files'])<len(pages.get(code,{}).get('files',{}))*.85:
                    raise ValueError('Shrinking ARIA response archive')
            else:
                root=GSI+'tech_data/'+code+'/'
                latest=gsi_page(code,fetch(root+code+'-lp.html'),specs[code])
                if latest['direct']:
                    time.sleep(2)
                    latest['files']=gsi_files(fetch(root+'download-e.html'))
                if latest['files']<pages.get(code,{}).get('files',0)*.85:
                    raise ValueError('Shrinking GSI file list')
            pages[code]=latest
            probe.accept([],0)
        except Exception as exc:
            probe.issue(exc)
            if isinstance(exc,RateLimited) or len(probe.problems)>1:break
    result[key]={'catalog':codes,'pages':{c:pages[c] for c in codes if c in pages}}

def commit(result):
    for k,path in FILES.items():
        if k in result:write(path,result[k])

def bind(cases,usgs):
    linked=[]
    for code,day in cases.items():
        if code not in usgs or day!=usgs[code][0]:raise ValueError('Review geodesy source and UTC origin')
        linked.append(usgs[code][1])
    if not linked:raise ValueError('Missing earthquake association')
    return linked

def compatible(key,page,owners,usgs):
    # Only an exact published COSEIS product identifier can auto-link a new
    # directory. Never infer the parent event from the folder date alone.
    keys={owners.get(frame) for frame in page.get('frames',[])}
    if len(keys)!=1 or None in keys:return []
    owner=keys.pop()
    if owner not in usgs or not key.startswith(usgs[owner][0].replace('-','')):return []
    return [usgs[owner][1]]

def role(name):
    if DOC.search(name):return 'docs'
    if re.search('(?i)gps|gnss|tseries',name):return 'gnss'
    if re.search(r'(?i)(?:^|[/_-])(?:cor[r]?|coh|coherence|ion|east|north|up|inc|los_[enu]|azimuth_angle|look)(?:[._-]|$)',name):
        return 'aux'
    if re.search(r'(?i)(?:^|[/_-])(?:off|az|rng|offset|along[_-]track)(?:[._-]|$)',name):return 'offset'
    if re.search(r'(?i)wrp|(?<!un)wrapped|_wrap\b|\.kmz$',name):return 'map'
    return 'sar'

def generate(events,by):
    specs=read(SPEC)
    pins={p['id']:p for p in read(CONFIG/'selected.json') if 'GSI'in p.get('sources',[])}
    usgs={s['id']:(s['t'][:10],e['id']) for e in events if (s:=e['solutions'].get('usgs'))}
    owners={f['name']:f['owner'] for f in read(coseis.FILE,{}).get('frames',[])}
    result={}
    for key,path in FILES.items():
        inventory=read(path)
        pages=inventory['pages']
        if not specs[key].keys()<=pages.keys():raise ValueError('Unverified agency release')
        seen=set();totals=Counter();pending=[]
        for code in inventory['catalog']:
            if not (is_case(code) if key=='aria' else CODE.fullmatch(code)):
                raise ValueError('Untrusted geodetic directory')
            page=pages.get(code)
            selected=specs[key].get(code)
            if not page:
                pending.append(code)
                continue
            if key=='gsi':
                if not selected:
                    pending.append(code)
                    continue
                ids=bind(selected['events'],usgs)
                item=dict(selected,code=code,**page)
                item.pop('events')
                if 'doi' in item:
                    p=pins[item['doi']]
                    if p['attach']!=list(selected['events']) or p['kind']!='data':raise ValueError('Inconsistent GSI DOI')
                    item.update(title=p['translation'],original=p['title'],zh=p['zh'],en=p['en'])
                    totals['dois']+=1
                if type(item['files'])!=int or item['files']<1 or type(item['direct'])!=bool:
                    raise ValueError('Invalid GSI inventory')
            else:
                files=page['files']
                if not files or not any(role(n)!='docs' for n in files):
                    if selected:raise ValueError('Geodetic release lost all products')
                    continue
                ids=bind(selected,usgs) if selected else compatible(code,page,owners,usgs)
                if not ids:
                    pending.append(code)
                    continue
                rows=[]
                for name,n in files.items():
                    if not geodetic(name) or type(n)!=int or n<1:raise ValueError('Unexpected ARIA file')
                    kind=role(name)
                    totals['docs' if kind=='docs' else 'files']+=1
                    totals['nisar']+=int('nisar'in name.lower() and kind!='docs')
                    rows.append([name,n,kind])
                item={'code':code,'files':rows}
                if not selected:item['automatic']=True
            item['shared']=ids
            for i in ids:
                by.setdefault(i,{}).setdefault(key,[]).append(item)
                seen.add(i)
            totals['sets']+=1
        result[key]=dict(totals,events=len(seen),review=pending)
    return result
