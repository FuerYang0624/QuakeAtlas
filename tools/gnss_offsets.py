"""Nevada Geodetic Laboratory earthquake offset products.

Read the NGL releases independently of the regional station availability
index. Only station counts and a derived horizontal displacement summary
are retained. The actual tables, figures and station credits stay at NGL.
"""
from __future__ import annotations
import math, re, time
from collections import defaultdict
from datetime import date
from html.parser import HTMLParser
from urllib.parse import urljoin
from fetch import CONFIG, DATA, RateLimited, get, read, write

SOURCE='nglOffsets'
ROOT='https://geodesy.unr.edu/'
FILES=ROOT+'news_items/'
FILE=DATA/'observations'/'ngl-offsets.json'
SPEC=CONFIG/'ngl-offsets.json'
PATH=re.compile(r'20\d\d[01]\d[0-3]\d/[A-Za-z0-9][A-Za-z0-9_.-]{2,149}\.(?:png|txt)')
IDENT=re.compile(r'(?:^|_)((?:[a-z]{2}\d|us[a-z])[a-z0-9]{6,12})(?=[_.])')
HEADER='Sta Lon Lat de(m) dn(m) du(m) sde(m) sdn(m) sdu(m)'.split()

def item(key):
    if not PATH.fullmatch(key) or '..' in key:return
    released,name=key.split('/')
    try:day=date.fromisoformat(released[:4]+'-'+released[4:6]+'-'+released[6:])
    except ValueError:return
    if name.endswith('.txt'):
        if not IDENT.match(name):return
        role='table'
    elif name.startswith(('MapOffsets_','Turkey2023Earthquakes_')):role='map'
    elif name.startswith('ResourcePlot_'):role='network'
    else:return
    return day,role,IDENT.findall(name)

class Catalogue(HTMLParser):
    def __init__(self):
        super().__init__()
        self.entries=set()
    def handle_starttag(self,tag,attrs):
        if tag not in ('img','a'):return
        link=dict(attrs).get('href' if tag=='a' else 'src')
        if not link:return
        href=urljoin(ROOT,link)
        if href.startswith(FILES) and item(key:=href[len(FILES):]):
            self.entries.add(key)

def catalogue(html):
    parser=Catalogue()
    parser.feed(html)
    parser.close()
    if not parser.entries:raise ValueError('Missing NGL earthquake releases')
    return sorted(parser.entries,reverse=True)

def summarize(raw):
    """Each source row gives a station, degrees, three offsets and errors in m."""
    lines=raw.strip().splitlines()
    if len(lines)<3 or lines[0].split()!=HEADER or not re.fullmatch(r'={8,}',lines[1].strip()):
        raise ValueError('NGL offset columns changed')
    values={}
    for line in lines[2:]:
        if not line.strip():continue
        parts=line.split()
        if len(parts)!=9:raise ValueError('Incomplete NGL station displacement')
        station=parts[0]
        lon,lat,e,n,u,se,sn,su=map(float,parts[1:])
        if (not re.fullmatch('[A-Z0-9]{4}',station) or station in values or
                not all(map(math.isfinite,(lon,lat,e,n,u,se,sn,su))) or
                not -180<=lon<=360 or not -90<=lat<=90 or min(se,sn,su)<0):
            raise ValueError('Invalid NGL station or coordinates')
        values[station]=math.hypot(e,n)
    if not values:raise ValueError('Empty NGL table')
    peak=max(values,key=values.get)
    return {'rows':len(values),'site':peak,'horizontalMM':round(1000*values[peak],1)}

def refresh(probe,result,deep):
    previous=read(FILE,{})
    links=catalogue(get(ROOT,text=True,timeout=20,size=2_000_000,attempts=2))
    if (len(links)<.95*len(previous.get('links',[])) or
            not read(SPEC)['special'].keys()<=set(links)):
        raise ValueError('NGL release list has shrunk')
    probe.accept([],len(links))
    tables=dict(previous.get('tables',{}))
    candidates=sorted((k for k in links if k.endswith('.txt')),key=lambda k:k in tables)
    for k in probe.batches(candidates,4 if deep else 2,lambda k:k):
        try:
            time.sleep(4)
            latest=summarize(get(FILES+k,text=True,timeout=23,size=2_000_000,attempts=1))
            if latest['rows']<.9*tables.get(k,{}).get('rows',0):
                raise ValueError('NGL offset table unexpectedly short')
            tables[k]=latest
            probe.accept([],0)
        except Exception as exc:
            probe.issue(exc)
            if isinstance(exc,RateLimited) or len(probe.problems)>=2:break
    result[SOURCE]={'links':links,'tables':{k:tables[k] for k in candidates if k in tables}}

def commit(result):
    if SOURCE in result:write(FILE,result[SOURCE])

def inventory(snapshot,specs,usgs,by):
    """Validate IDs and source dates. A shared picture never shares tables."""
    special=specs['special']
    links=snapshot['links'];tables=snapshot['tables']
    if (len(links)!=len(set(links)) or not special.keys()<=set(links)
            or not tables.keys()<={k for k in links if k.endswith('.txt')}):
        raise ValueError('Inconsistent NGL source directory')
    pending=[];receivers=set();stats=defaultdict(int);directory=defaultdict(set)
    for key in links:
        info=item(key)
        if not info:raise ValueError('Unexpected NGL product path')
        directory[key[:8]].update(info[2])
    for key in sorted(links,reverse=True):
        day,role,ids=item(key)
        if key in special:
            override=special[key]
            owners=list(override['events'])
            if any(owner not in usgs or usgs[owner][0]!=expected for owner,expected in override['events'].items()):
                raise ValueError('Recheck NGL product association')
            role=override['role']
            if role not in ('map','combined','network','pair') or key.endswith('.txt'):
                raise ValueError('NGL figure role')
        elif (len(ids)==1 and (role=='table' or len(directory[key[:8]])==1)
              and role!='network'):
            owner=specs['aliases'].get(ids[0],ids[0])
            if owner not in usgs or not 0<=(day-date.fromisoformat(usgs[owner][0])).days<=365:
                pending.append(key)
                continue
            owners=[owner]
        else:
            pending.append(key)
            continue
        shared=[usgs[x][1] for x in owners]
        if not shared or len(set(shared))!=len(shared):raise ValueError('NGL earthquake identifiers')
        record={'file':key,'date':day.isoformat(),'role':role,'shared':shared}
        if role=='table':
            summary=tables.get(key)
            if summary is None:
                pending.append(key)
                continue
            if (set(summary)!={'rows','site','horizontalMM'} or type(summary['rows'])!=int or
                    not 0<summary['rows']<=50000 or not re.fullmatch(r'[A-Z0-9]{4}',summary['site']) or
                    type(summary['horizontalMM']) not in (int,float) or not 0<=summary['horizontalMM']<=100000):
                raise ValueError('Invalid NGL table summary')
            record.update(summary)
            stats['tables']+=1
            stats['rows']+=record['rows']
        else:stats['figures']+=1
        receivers.update(shared)
        for i in shared:by.setdefault(i,{}).setdefault(SOURCE,[]).append(record)
    return dict(stats,events=len(receivers),review=pending)

def generate(events,by):
    usgs={s['id']:(s['t'][:10],e['id']) for e in events if (s:=e['solutions'].get('usgs'))}
    return inventory(read(FILE),read(SPEC),usgs,by)
