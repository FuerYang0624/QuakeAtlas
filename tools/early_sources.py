"""Resumable one-time metadata retrieval. Private cache, public identifiers only."""
from __future__ import annotations
import argparse,time,hashlib,gzip,json
from datetime import date
from pathlib import Path
from fetch import CACHE,now,iso,get,read,write,pack,RateLimited
import directories,update,usgs_works,isc_cn
from catalogue import jsonlines
from metadata import doi
from associate import FOCUS
ROOT=CACHE/'retro'
YEARS=[2004,2008,2001,2005,2003,2002,2006,2007,2009,2000]

def block(name,loader):
    folder=ROOT/name
    marker=folder.with_suffix('.receipt')
    path=folder.with_suffix('.gz')
    if marker.exists() and path.exists() and read(marker)['sha256']==hashlib.sha256(path.read_bytes()).hexdigest():return
    try:
        rows,meta=loader()
        data=gzip.compress(pack(rows).encode(),compresslevel=2,mtime=0)
        folder.parent.mkdir(parents=True,exist_ok=True)
        tmp=folder.with_suffix('.part');tmp.write_bytes(data);tmp.replace(path)
        write(marker,dict(at=iso(now()),sha256=hashlib.sha256(data).hexdigest(),count=len(rows),**meta))
        print(name,len(rows),meta.get('total',''),flush=True)
    except RateLimited:raise
    except update.err.HTTPError as e:
        if e.code in (400,401,403,422):raise
        print(name,'HTTP',e.code,flush=True)
    except Exception as e:print(name,'incomplete',type(e).__name__,str(e)[:120],flush=True)
def isc(y):
    time.sleep(3)
    probe=update.Probe('isc')
    directories.isc_period(probe,date(y,1,1),date(y,12,31))
    if not probe.rows:raise ValueError('empty bibliography')
    return probe.rows,dict(agency='ISC',year=y,references=sum(len(x['dois'])for x in probe.rows))

def cr(query):
    total=None;unique={};cursor='*'
    for _ in range(22):
        time.sleep(2)
        args=dict(query,rows=950,select=update.FIELDS+',ISSN',cursor=cursor)
        page=get(update.CR,args,timeout=65,attempts=2,size=55000000)['message']
        if total is None:total=page['total-results']
        if page['total-results']!=total:raise ValueError('changed count')
        n=len(unique)
        for raw in page['items']:
            # Count even a malformed legacy DOI in the provider total. The
            # normalization step independently rejects unsafe identifiers.
            if key:=raw.get('DOI'):unique[key.casefold()]=raw
        if len(unique)==total:
            return list(unique.values()),dict(query=query,total=total)
        cursor=page.get('next-cursor')
        if not cursor or len(unique)==n:break
    raise ValueError(f'partial {len(unique)} of {total}')

def resolve():
    # Match requests to ISC's exact DOI list across publication years.
    origins=[v for f in sorted((ROOT/'isc').glob('*.gz')) for v in json.loads(gzip.decompress(f.read_bytes()))]
    wanted={k for v in origins for k in v['dois'] if not any(x in k for x in ',|#&:')}
    def batch(group):
        time.sleep(2.1)
        wanted=set(group)
        q={'filter':','.join('doi:'+k for k in group),'rows':len(group),'select':update.FIELDS+',ISSN'}
        msg=get(update.CR,q,timeout=42,attempts=2)['message']
        if len(msg['items'])!=msg['total-results'] or any(doi(r['DOI']) not in wanted for r in msg['items']):
            raise ValueError('Unreconciled DOI response')
        return msg['items'],dict(requested=len(group),total=msg['total-results'])
    group=[];length=0
    def save_group(group):
        key=hashlib.sha256(pack(group).encode()).hexdigest()[:18]
        try:block('refs/'+key,lambda:batch(group))
        except update.err.HTTPError as e:
            if e.code!=400 or len(group)<=1:raise
            mid=len(group)//2
            save_group(group[:mid]);save_group(group[mid:])
    for d in sorted(wanted):
        if len(group)>=70 or length+len(d)+5>2650:
            save_group(group)
            group=[];length=0
        group.append(d);length+=len(d)+5
    if group:save_group(group)

def chinese():
    refs={}
    for f in sorted((ROOT/'isc').glob('*.gz')):
        for ev in json.loads(gzip.decompress(f.read_bytes())):
            for p in ev.get('cn',[]):
                refs.setdefault(p['id'],{})[p['title'],p['journal'],p['date']]=p
    for key,values in sorted(refs.items()):
        if len(values)!=1:continue
        p=next(iter(values.values()))
        def validated():
            time.sleep(1.8)
            if not isc_cn.registered(p):return [],dict(source='DOI',matched=False)
            enhanced=None
            if ref:=p.get('_archive'):
                try:
                    time.sleep(1.1)
                    body=get('https://html.rhhz.net/dqwlxb/'+ref+'.htm',text=True,timeout=12,attempts=1,size=4200000)
                    enhanced=isc_cn.from_journal(p,isc_cn.metadata(body),ref)
                except (OSError,ValueError,TimeoutError):pass
            return [enhanced or p],dict(source='DOI',matched=True)
        block('cn/'+hashlib.sha256(key.encode()).hexdigest()[:22],validated)

def chinese_issues(y,q):
    start=date(y,q*3+1,1)
    stop=date(y+int(q==3),(q+1)%4*3+1,1)-update.timedelta(days=1)
    probe=update.Probe('domestic')
    update.issue_window(probe,update.CN_JOURNALS,start.isoformat(),stop.isoformat())
    if probe.problems or not probe.calls:raise ValueError('Unverified OpenAlex issue window')
    return probe.rows,dict(checked=probe.total,start=str(start),end=str(stop))

def agency(origin,year):
    if origin=='geoscope':
        time.sleep(2)
        page=get(directories.GEOSCOPE,{'year':year},text=True,timeout=24,attempts=2,size=1500000)
        return directories.geoscope(page,year),dict(agency=origin,year=year)
    if origin=='gfz':
        time.sleep(2)
        params=dict(starttime=f'{year}-01-01',endtime=f'{year}-12-31T23:59:59',minmagnitude='5.9',format='text')
        rows=directories.geofon(get(directories.GFZ,params,timeout=30,attempts=2,text=True,size=3000000))
        if not rows:raise ValueError('No GEOFON entries')
        return rows,dict(agency=origin,year=year)
    seen=set()
    rows=[]
    offset=None
    for _ in range(12):
        time.sleep(2.4)
        path=directories.gcmt_query(date(year,1,1),date(year,12,31),offset)
        items,offset=directories.cmt_page(get(path,text=True,timeout=35,attempts=2,size=1500000))
        if not items or seen.intersection(x['id'] for x in items):raise ValueError('Unexpected GCMT page')
        seen.update(v['id'] for v in items)
        rows.extend(items)
        if offset is None:return rows,dict(agency=origin,year=year)
    raise ValueError('GCMT pagination limit')

def years():
    for term in ('earthquake','tsunami','aftershock','coseismic','earthquakes','地震','postseismic'):
        for y in YEARS:
            f=f'from-pub-date:{y}-01-01,until-pub-date:{y}-12-31,type:journal-article'
            block(f'title/{term}-{y}',lambda:cr({'query.title':term,'filter':f}))
def core():
    for y in YEARS:
        for name,primary in [('geo','0094-8276 0012-821X 0027-8424'),('seis','0037-1106 0895-0695 0956-540X 0148-0227 1343-8832 0040-1951')]:
            series=','.join('issn:'+i for i in primary.split())
            f=f'from-pub-date:{y}-01-01,until-pub-date:{y}-12-31,type:journal-article,'+series
            block(f'core/{name}-{y}',lambda:cr({'filter':f}))

def warehouse(y,term):
    rows={}
    for n in range(1,12):
        time.sleep(3)
        items,total=usgs_works.page(dict(startYear=y,endYear=y,title=term),n,160)
        for v in items:rows[str(v['indexId'])]=v
        if len(rows)==total:return list(rows.values()),dict(year=y,title=term,total=total)
        if not items:break
    raise ValueError('unstable publication count')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',choices=['core','titles','isc','warehouse','refs','cn','gfz','gcmt','regional','geoscope'])
    src=parser.parse_args().source
    if src=='isc':
        for y in YEARS:block(f'isc/{y}',lambda:isc(y))
    if src=='geoscope':
        for y in range(2004,2010):block(f'{src}/{y}',lambda:agency(src,y))
    if src in ('gfz','gcmt'):
        for y in YEARS:block(f'{src}/{y}',lambda:agency(src,y))
    if src=='regional':
        for y in YEARS:
            for q in range(4):block(f'regional/{y}-{q+1}',lambda:chinese_issues(y,q))
    if src=='cn':chinese()
    if src=='refs':resolve()
    if src=='titles':years()
    if src=='core':core()
    if src=='warehouse':
        for term in ('earthquake','tsunami','coseismic','aftershock'):
            for year in YEARS:block(f'warehouse/{year}-{term}',lambda:warehouse(year,term))
