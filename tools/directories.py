"""Independent agency records. Do not move an epicentre or mint an event here."""
from __future__ import annotations
from datetime import date
from xml.etree import ElementTree as ET
from html import unescape
import math,re,urllib.parse,time
import geoscope_files
from catalogue import Pool,seconds,distance
from fetch import asdate,iso,get,now,RateLimited,timedelta
from metadata import doi
from isc_cn import citation

ISC='https://www.isc.ac.uk/cgi-bin/bibsearch.pl'
GFZ='https://geofon.gfz.de/fdsnws/event/1/query'
ID={'geoscope':geoscope_files.ID,'gfz':r'gfz[0-9]{4}[a-z]{4,7}','isc':r'[0-9]{5,12}','gcmt':r'(?:20[0-9]{10}|[01][0-9][0-3][0-9]0[0-5])[A-Z]'}

def valid(agency,v):
    try:
        if agency=='gcmt' and len(v['id'])==7:
            # Global CMT used MMDDYY + a letter before 2005. Check the
            # actual reference origin before exposing this short identifier.
            if v['id'][:6]!=asdate(v['t']).strftime('%m%d%y'):return False
        return (re.fullmatch(ID[agency],v['id']) and v['t'].endswith('Z') and
                asdate(v['t']).year>=1999 and -90<=v['lat']<=90 and -180<=v['lon']<=180 and
                (v.get('m') is None and agency=='isc' or -3<=v['m']<=10.5) and
                (agency!='geoscope' or -15<=v['z']<=900) and
                (agency!='gcmt' or (len(v['center'])==3 and -90<=v['center'][0]<=90 and
                 -180<=v['center'][1]<=180 and 0<=v['center'][2]<=900 and abs(v['shift'])<=500)) and
                (agency!='gfz' or (-15<=v['z']<=900 and re.fullmatch(r'[a-zA-Z()0-9]{1,12}',v['type']))))
    except (TypeError,ValueError,KeyError,OverflowError):return False

def same(old,v):
    """Conservative independent arrival-time, epicentre and magnitude bounds."""
    dt=abs(seconds(old['t'])-seconds(v['t']))
    if dt>18:return False
    d=distance(old,v)
    if d>65:return False
    if v.get('m') is None:return dt<=5 and d<=20
    dm=abs(old['m']-v['m'])
    if dm>.85 and not (dm<=1.15 and d<=15 and dt<=3):return False
    return (dt<=10 and d<=45) or (dt<=6 and dm<=.45) or (dm<=.35 and d<=25)

def match(pool,v):
    """Test against *all* solutions and reserved events. Never take first of a pair."""
    t=seconds(v['t'])
    seen=set()
    unique=None
    for slot in range((t-18)//30,(t+18)//30+1):
        for e in pool.times.get(slot,()):
            if id(e) in seen:continue
            seen.add(id(e))
            if any(same(old,v) for old in e['solutions'].values()):
                if unique is not None:return
                unique=e
    return unique

def pairs(pool,records):
    # Inverse uniqueness matters for closely spaced aftershocks as well.
    pairs={}
    for item in records:
        event=match(pool,item)
        if event is None:continue
        key=id(event)
        if key in pairs:pairs[key]=None
        else:pairs[key]=(event,item)
    return [x for x in pairs.values() if x]

def attach(pool,name,records):
    added=0
    taken={ev[name]['id']:ev for ev in pool.events if name in ev}
    for ev,v in pairs(pool,records):
        if not ev.get('id'):continue
        if name=='geoscope' and v['t']>='2014' and ev['solutions'].get('usgs',{}).get('id') not in (None,v['id']):
            # An exact agency code available from both catalogues beats proximity.
            continue
        old=ev.get(name,{})
        if (v['id'] in taken and taken[v['id']] is not ev) or (old and old['id']!=v['id']):continue
        if not valid(name,v):continue
        data={k:v[k] for k in ('id','t','lat','lon','m','z','type','mt','center','shift') if k in v and v[k] is not None}
        if name=='geoscope':
            files=v.get('files') or (old.get('files') if old.get('t')==v['t'] else None)
            if geoscope_files.valid(v,files):data['files']=files
        if old.get('mt') and 'mt' not in data:data['mt']=True
        if old!=data:ev[name]=data;added+=1
    return added

# GEOSCOPE changed from local archive names to network event codes in 2014.
# Its table gives the agency origin. Presence here does not guarantee an STF.
GEOSCOPE='https://geoscope.ipgp.fr/index.php/en/earthquake-data/catalogs-of-earthquakes'
GEO_ROW=re.compile(
    r"""<tr>\s*<td>\s*<a href=['"]([^'"]+)['"][^>]*>(\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2})</a>\s*</td>"""
    +r'\s*<td>([+.\d-]+)</td>'*4+r'\s*<td>.*?</td>\s*</tr>',re.S)

LEGACY_ROW=re.compile(
    r"""<tr><td><a href=['"]([^'"]+)['"] target=_blank>(\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2})</a></td>"""
    +r'<td>([+.\d-]+)</td>'*3+r'<td>([+.\d-]+)\s+[^<>]+</td></tr>')

def geoscope(text,year):
    body=text.partition('id="earthquake-catalog"')[2].partition('<tbody>')[2]
    table,end,_=body.partition('</tbody>')
    if not end:raise ValueError('Missing GEOSCOPE catalogue')
    items={}
    # The first two archived events combine depth and location in one cell.
    regex=LEGACY_ROW if year==2004 and 'target=_blank' in table else GEO_ROW
    for link,origin,m,lat,lon,depth in regex.findall(table):
        expected=(rf'/seismes/events/{year}/([a-z0-9_-]+)/event\.html' if year<2014
                  else r'/scripts/seismes/fiche\.php\?seis=([a-z0-9_-]+)')
        code=re.fullmatch(expected,link)
        if not code or not origin.startswith(str(year)+'/'):raise ValueError('Wrong GEOSCOPE year or link')
        k=code[1]
        v=dict(id=k,t=origin.replace('/','-').replace(' ','T')+'Z',m=float(m),lat=float(lat),lon=float(lon),z=float(depth))
        if not valid('geoscope',v) or k in items:raise ValueError('Invalid GEOSCOPE identifier or origin')
        items[k]=v
    if len(items)!=table.count('<tr') or (not items and year not in (now().year,2005)):
        raise ValueError('Incomplete GEOSCOPE catalogue')
    return list(items.values())

def fetch_geoscope(probe,deep=False,pool=None):
    today=now().date()
    years=[today.year]
    if deep or today.month==1:years.append(today.year-1)
    if deep:years.append(2006+today.toordinal()%(today.year-2007))
    for year in years:
        try:
            page=get(GEOSCOPE,{'year':year},text=True,timeout=24,attempts=2,size=1500000)
            if year==today.year and 'Not available for the year '+str(year)+'.' in page and 'id="earthquake-catalog"' not in page:
                probe.issue('new year pending')
                if year-1 not in years:years.append(year-1)
                continue
            records=geoscope(page,year)
        except RateLimited:raise
        except (ValueError,TimeoutError,OSError)as e:
            probe.issue(e)
            continue
        probe.accept(records)
        probe.queries.append(str(year))

    if not pool:return
    # Rotate old pages even when the corresponding annual directory was not
    # requested. A failed page, missing title or changed format keeps the last
    # checked inventory. Only the matched record is allowed to supply files.
    records={row['id']:row for row in probe.rows}
    known={e['geoscope']['id']:e['geoscope'] for e in pool.events if e.get('id') and 'geoscope' in e}
    more={k:v.copy() for k,v in known.items() if k not in records}
    selected=[]
    for e,v in pairs(pool,[*records.values(),*more.values()]):
        if not e.get('id') or e.get('geoscope',v)['id']!=v['id']:continue
        if v['t']>='2014' and e['solutions'].get('usgs',{}).get('id') not in (None,v['id']):continue
        selected.append(v)
    selected.sort(key=lambda v:(v['id'] not in known,'files' not in known.get(v['id'],{}),v['t']),reverse=True)
    for v in probe.batches(selected,6 if deep else 2,lambda r:(r['id'],r['t'])):
        try:
            time.sleep(2)
            text=get(geoscope_files.page(v),text=True,attempts=1,timeout=16,size=1500000)
            v['files']=geoscope_files.parse(v,text)
            probe.queries.append(v['id'])
            probe.accept([v] if v['id'] in more else [],n=0)
        except RateLimited:raise
        except Exception as ex:probe.issue(ex)

def geofon(text):
    if text is None:return []
    if not text.startswith('#EventID|Time|Latitude|Longitude|Depth/km|'):raise ValueError('GEOFON header')
    records={}
    for line in text.splitlines()[1:]:
        if not line.strip():continue
        parts=line.split('|')
        if len(parts)!=14:raise ValueError('GEOFON columns')
        k,t,la,lo,z,_,_,_,_,typ,m,_,_,kind=parts
        if kind not in ('','earthquake'):continue
        row=dict(id=k,t=iso(asdate(t.rstrip('Z')+'Z')),lat=float(la),lon=float(lo),z=float(z),m=float(m),type=typ)
        if not valid('gfz',row) or k in records:raise ValueError('GEOFON event')
        records[k]=row
    return list(records.values())

def mechanisms(xml):
    if xml is None:return set()
    if re.search(r'<!DOCTYPE|<!ENTITY',xml,re.I):raise ValueError('Unexpected XML declaration')
    doc=ET.fromstring(xml)
    if not doc.tag.endswith('quakeml'):raise ValueError('GEOFON response')
    result=set()
    for entry in doc.findall('.//{*}event'):
        key=entry.get('publicID','').rsplit('/',1)[-1]
        ref=entry.findtext('{*}preferredFocalMechanismID')or''
        if re.fullmatch(ID['gfz'],key) and '/FocalMechanism/' in ref:result.add(key)
    return result

def fetch_gfz(probe):
    end=now()
    since=max((end-timedelta(days=35)).date(),date.fromisoformat(probe.start(10)))
    params=dict(starttime=str(since)+'T00:00:00',endtime=iso(end)[:-1],minmagnitude='4.5')
    rows=geofon(get(GFZ,dict(params,format='text'),timeout=28,attempts=2,text=True,size=3_000_000))
    probe.accept(rows)
    if not rows:return
    ids=mechanisms(get(GFZ,dict(params,format='xml',minmagnitude='5.25'),timeout=31,attempts=1,text=True,size=6_000_000))
    for row in rows:
        if row['id'] in ids:row['mt']=True

def bib_url(a,b,year=None):
    """ISC's CGI requires percent-encoded time separators."""
    params=dict(searchshape='GLOBAL',start_year=a.year,start_month=f'{a.month:02}',start_day=f'{a.day:02}',
        stime='00:00:00',end_year=b.year,end_month=f'{b.month:02}',end_day=f'{b.day:02}',etime='23:59:59',sortby='day')
    if year:params.update(minyear=year)
    return ISC+'?'+urllib.parse.urlencode(params)

class SplitRequired(ValueError):pass

ISC_ORIGIN=re.compile(r'^(\S+)\s+(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\s+(-?[\d.]+)\s+(-?[\d.]+)(?:\s+(-?[\d.]+))?(?:\s+.*?=\s+(-?[\d.]+))?\s+(\d+)(?:\s+\S.*)?$')
def bibliography(page):
    """Group repeated origin headers before checking reference counts.

    Some ISC entries repeat the reference, and the two 2012 Sanriku
    subevents have interleaved rows. Never combine them by time alone.
    """
    if 'limited to 500 seismic events' in page:raise SplitRequired()
    if 'Search summary:' not in page or '</html>' not in page:raise ValueError('ISC response')
    blocks=page.split('<hr><pre>')[1:]
    if not blocks:
        if re.search(r'(?:no (?:matching )?(?:seismic )?events (?:were )?found|no events with references were found|no events match)',page,re.I):return []
        raise ValueError('Unknown ISC response')
    groups={}
    for block in blocks:
        header,sep,body=block.partition('</pre>')
        link=re.search(r'event_id=(\d+)&[^>]*>(\d+)</a>',header)
        if not sep or not link or link[1]!=link[2]:raise ValueError('ISC event header')
        info=ISC_ORIGIN.fullmatch(header[link.end():].strip())
        if not info:raise ValueError('Bad ISC origin')
        _,t,lat,lon,_,mag,n=info.groups()
        rec=dict(id=link[1],t=t.replace(' ','T')+'Z',lat=float(lat),lon=float(lon),m=float(mag) if mag else None)
        if not valid('isc',rec):raise ValueError('ISC event quality')
        v=groups.setdefault(rec['id'],dict(rec,total=int(n),count=0,dois=set()))
        if any(rec[k]!=v[k] for k in rec) or v['total']!=int(n):raise ValueError('Inconsistent ISC ID')
        v['count']+=body.count('<br></br>')
        for m in re.finditer(r'<a href="https?://(?:dx\.)?doi\.org/([^"]+)"[^>]*>([^<]+)</a>',body,re.I):
            href,label=m.groups()
            key=doi(unescape(href))
            if not key or doi(unescape(label))!=key:continue
            v['dois'].add(key)
            if key.startswith(('10.6038/','10.11939/','10.13203/','10.3969/','10.12090/')):
                line=body[max(0,m.start()-4801):m.start()].rsplit('<br></br>',1)[-1]
                if row:=citation(key,line):v.setdefault('cn',[]).append(row)
    if any(v['count']<v['total'] for v in groups.values()):raise ValueError('Incomplete ISC bibliography')
    return [dict(v,dois=sorted(v['dois'])) for v in groups.values()]

# CMTSOLUTION contains two origins. The first is the catalogue hypocentre.
# Only it may identify a shock. The inversion's centroid follows time shift.
CMT='https://www.globalcmt.org/cgi-bin/globalcmt-cgi-bin/CMT5/form'

def gcmt_query(a,b,offset=None):
    p=dict(itype='ymd',yr=a.year,mo=a.month,day=a.day,otype='ymd',oyr=b.year,omo=b.month,oday=b.day,
           jyr=1976,jday=1,ojyr=1976,ojday=1,nday=1,lmw='6.0',umw=10,lms=0,ums=10,lmb=0,umb=10,
           llat=-90,ulat=90,llon=-180,ulon=180,lhd=0,uhd=1000,lts=-9999,uts=9999,
           lpe1=0,upe1=90,lpe2=0,upe2=90,list=4)
    if offset is not None:p.update(start=offset)
    return CMT+'?'+urllib.parse.urlencode(p)

def cmt_page(page):
    if 'Output in CMTSOLUTION format' not in page or '</html>' not in page:
        raise ValueError('GCMT response')
    more=re.search(r'&start=(-?\d+)">More solutions',page)
    if not more and 'End of events found with given criteria.' not in page:
        raise ValueError('Incomplete GCMT page')
    rows=[]
    lines=page.splitlines()
    for i,line in enumerate(lines):
        if not line.startswith('event name:'):continue
        key=line.split(':',1)[1].strip()
        header=re.match(r'^\s*[A-Za-z][A-Za-z0-9 ]*?(20\d\d)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+([\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)',lines[i-1])
        if not header:raise ValueError('GCMT reference solution')
        y,mo,d,h,mi,sec,la,lo,z=header.groups()
        instant=asdate(f'{y}-{int(mo):02}-{int(d):02}T{int(h):02}:{int(mi):02}:00Z')+timedelta(seconds=float(sec))
        val={}
        for j,name in enumerate(('time shift','half duration','latitude','longitude','depth',
                                 'Mrr','Mtt','Mpp','Mrt','Mrp','Mtp'),1):
            label,_,v=lines[i+j].partition(':')
            if label.strip()!=name:raise ValueError('GCMT field')
            val[name]=float(v)
            if not math.isfinite(val[name]):raise ValueError('Non-finite GCMT field')
        # A rounded consistency gate only. Do not advertise a reconstructed
        # magnitude as a value supplied by the project.
        moment=math.sqrt(sum(val[k]**2 for k in ('Mrr','Mtt','Mpp'))/2+
                         sum(val[k]**2 for k in ('Mrt','Mrp','Mtp')))
        guard=round((math.log10(moment)-16.1)*2/3,2)
        row=dict(id=key,t=iso(instant),lat=float(la),lon=float(lo),m=guard,
                 center=[val['latitude'],val['longitude'],val['depth']],shift=val['time shift'])
        if not valid('gcmt',row) or guard<5.8:raise ValueError('GCMT quality')
        rows.append(row)
    if len(rows)!=page.count('event name:') or (not rows and more):raise ValueError('GCMT incomplete output')
    return rows,more[1] if more else None

def fetch_gcmt(probe):
    end=now().date()
    start=end-timedelta(days=125)
    seen=set()
    offset=None
    for _ in range(4):
        page=get(gcmt_query(start,end,offset),text=True,timeout=40,attempts=2,size=1_000_000)
        items,offset=cmt_page(page)
        if seen.intersection(x['id'] for x in items):raise ValueError('Repeated GCMT page')
        seen.update(v['id'] for v in items)
        probe.accept(items)
        if offset is None:return
    raise ValueError('GCMT pagination limit')

def isc_period(probe,a,b,depth=0):
    page=get(bib_url(a,b),timeout=32,attempts=1,size=6_000_000,text=True)
    try:items=bibliography(page)
    except SplitRequired:
        if depth>=2 or b<=a:raise
        cut=a+(b-a)//2
        isc_period(probe,a,cut,depth+1)
        isc_period(probe,cut+timedelta(days=1),b,depth+1)
        return
    if any(not a<=asdate(v['t']).date()<=b for v in items):raise ValueError('Incorrect ISC time range')
    probe.accept(items)

def fetch_isc(probe):
    """Check recent events and one historical quarter per refresh.

    Only advance a completed period. This also catches publications that are
    added long after the event or backdated by the publisher.
    """
    today=now().date()
    recent=today-timedelta(days=184)
    isc_period(probe,recent,today)
    cursor=probe.previous.get('nextQuarter',0)
    if not isinstance(cursor,int) or cursor<0 or cursor>=4*(recent.year-2000)+(recent.month-1)//3:cursor=0
    year=2000+cursor//4
    month=cursor%4*3+1
    start=date(year,month,1)
    end=date(year+int(month==10),month+3 if month<10 else 1,1)-timedelta(days=1)
    probe.queries.append(f'{start} – {end}')
    isc_period(probe,start,end)
    probe.next_quarter=cursor+1
