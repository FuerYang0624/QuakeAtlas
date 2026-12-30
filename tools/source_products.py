"""Event-specific InSAR response pages and USGS finite-fault inversions.

Use the agency identifier and check the origin. Do not treat product activation
as an acquisition or a modeled displacement as a station measurement.
"""
from __future__ import annotations
import regional_models, strongmotion, coseis, geodata, gnss_offsets
import base64,hashlib,json,math,re,time
from collections import Counter
from bs4 import BeautifulSoup
from catalogue import DATA,UTC,USGS,datetime,iso,seconds,distance,pack,get,save,jsonlines,RateLimited

ROOT=DATA/'observations'
COMET='https://comet.nerc.ac.uk/earthquakes/'
EIDP=COMET+'COMET_EIDP.html'
HOST='https://earthquake.usgs.gov/'
DETAIL=HOST+'earthquakes/feed/v1.0/detail/'
DOCS=HOST+'data/finitefault/'
ID=re.compile('[a-z][a-z0-9_]{4,45}')
COLUMNS=('Location','Date & Time (UTC)','Magnitude','Depth (km)','USGS ID',
         'Latitude','Longitude','LiCSAR Data','Date','last_30')
PRODUCTS=('complete_inversion.fsp','basic_inversion.param','FFM.geojson','moment_rate.mr',
          'surface_deformation.disp','CMTSOLUTION','resampled_interferograms.zip',
          'fits.zip','waveplots.zip','coulomb.inp','slip.png','moment_rate.png')
MAX_RESULTS=3000

def origin(key,t,lat,lon,m):
    if (not ID.fullmatch(key) or t<'2010-01-01' or not -90<=lat<=90 or not -180<=lon<=180
          or not 0<m<10):raise ValueError('Origin outside range')
    seconds(t)
    return dict(id=key,t=t,lat=lat,lon=lon,m=m)

def same(a,b):
    return (a['id']==b['id'] and abs(seconds(a['t'])-seconds(b['t']))<=18
            and distance(a,b)<=65 and abs(a['m']-b['m'])<=1.)

def responses(body):
    doc=BeautifulSoup(body,'html.parser')
    tables=[]
    for el in doc.select('script[type="application/json"]'):
        data=json.loads(el.string or '{}')
        q=data.get('x') if isinstance(data,dict) else None
        if not isinstance(q,dict) or not q.get('container'):continue
        headers=BeautifulSoup(q['container'],'html.parser').find_all('th')
        if tuple(th.get_text(strip=True)for th in headers)==COLUMNS:tables.append(q['data'])
    if len(tables)!=1 or len(tables[0])!=len(COLUMNS):raise ValueError('Unknown EIDP table')
    out={}
    for row in zip(*tables[0],strict=True):
        _,stamp,mag,_,key,lat,lon,link,day,_=row
        date=datetime.strptime(stamp,'%Y-%m-%d %H:%M:%S').replace(tzinfo=UTC)
        tag=BeautifulSoup(link,'html.parser').find('a')
        if (key in out or not tag or tag.get('href')!=COMET+key+'.html' or
            date.date().isoformat()!=day):raise ValueError('Inconsistent EIDP record')
        out[key]=origin(key,iso(date),lat,lon,mag)
    return out

def update_comet(probe,result):
    items=responses(get(EIDP,text=True,timeout=40,attempts=2,size=12_000_000))
    previous=list(jsonlines(ROOT/'comet.jsonl'))
    if (len(items)<max(800,.97*len(previous)) or
        max(v['t']for v in items.values())<max((v['t']for v in previous),default='')):
        raise ValueError('Old or truncated EIDP table')
    result['comet']=sorted(items.values(),key=lambda p:p['id'])
    probe.accept([],len(items))

def comcat(item):
    prop=item['properties']
    lon,lat,_=item['geometry']['coordinates'][:3]
    if prop['type']!='earthquake':raise ValueError('Not a seismic origin')
    result=origin(item['id'],iso(datetime.fromtimestamp(prop['time']/1000,UTC)),lat,lon,prop['mag'])
    result['updated']=int(prop['updated'])
    return result

def inventory(body):
    rows=body['features']
    if (body['type']!='FeatureCollection' or body['metadata']['status']!=200
        or len(rows)>=MAX_RESULTS or body['metadata'].get('count',len(rows))!=len(rows)):
        raise ValueError('Invalid product catalogue')
    out={}
    for r in rows:
        v=comcat(r)
        if v['id'] in out or ',finite-fault,' not in r['properties']['types']:
            raise ValueError('Duplicate or missing product')
        out[v['id']]=v
    return out

def prefix(code,version,pdl=False):
    base=f'pdl/products/urn:usgs-product:us:finite-fault:{code}:{version}/contents/' if pdl else f'product/finite-fault/{code}/us/{version}/'
    return HOST+base

def attributes(meta):
    out={}
    for field,name,limit in [('maximum-slip','slip',200),('segments','segments',100),
                     ('derived-magnitude','mw',10),('average-rupture-velocity','vr',12),
                     ('average-rise-time','rise',600)]:
        if field not in meta or name=='mw' and meta.get('derived-magnitude-type')!='Mw':continue
        v=int(meta[field]) if name=='segments' else float(meta[field])
        if 0<v<=limit:out[name]=v
    return out

# Historical web/web1/web2 packages are not directly interchangeable with
# a current USGS model. Keep separate file groups and all original filenames.
ARCHIVE=re.compile(r'web[12]?/(?:[A-Za-z0-9_-]{1,45}\.(?:fsp|param|mr|disp)|CMTSOLUTION|(?:mr|moment_rate)\.png|[A-Za-z0-9_-]{1,45}_(?:slip2?\.png|(?:coulomb|ffm)\.inp))')
def archive_names(p):
    # Prefer the event-code FSP over duplicate SRCMOD-style files, without
    # inferring model parameters from a folder number or a file name.
    code=re.escape(p['properties']['eventsourcecode'])
    return sorted(s for s in p['contents'] if ARCHIVE.fullmatch(s) and
                  (not s.endswith('.fsp') or re.fullmatch(r'web[12]?/'+code+r'\.fsp',s)))

def product(p,aliases,archive=False):
    attr=p['properties'];code=p['code'];version=p['updateTime']
    if (p['type']!='finite-fault' or p['status']!='UPDATE' or p['source']!='us' or
        type(version) is not int or not 10**12<version<10**13 or
        not ID.fullmatch(code) or p['id']!=f'urn:usgs-product:us:finite-fault:{code}:{version}' or
        attr['eventsource']+attr['eventsourcecode'] not in aliases or
        not any(code==v or re.fullmatch(re.escape(v)+r'_\d{1,3}',code) for v in aliases)):
        raise ValueError('Invalid product identity')
    files=[];flavors=set()
    for name in archive_names(p) if archive else PRODUCTS:
        if name not in p['contents']:continue
        item=p['contents'][name]
        if item.get('length',0)<=0:continue
        pdl=item['url']==prefix(code,version,True)+name
        if not pdl and item['url']!=prefix(code,version)+name:
            raise ValueError('Unexpected product file location')
        flavors.add(pdl);files.append(name)
    if not files or len(flavors)!=1:raise ValueError('Unrecognized product files')
    if archive:return dict(code=code,version=version,pdl=flavors.pop(),files=files,archive=True)
    return dict(code=code,version=version,pdl=flavors.pop(),files=files,
                reviewed=attr.get('review-status')=='reviewed',**attributes(attr))

def details(body,wanted):
    event=comcat(body)
    if not same(event,wanted) or event['updated']<wanted['updated']:
        raise ValueError('Stale or mismatched event')
    meta=body['properties']
    aliases={a for a in meta['ids'].split(',') if ID.fullmatch(a)}
    if event['id']not in aliases:raise ValueError('Missing ComCat ID')
    # Some historic responses retain a bundled web1/web2 archive in
    # addition to newer individual models. Do not count those plots twice.
    all_products=meta['products']['finite-fault']
    models=[product(p,aliases)for p in all_products if 'complete_inversion.fsp'in p['contents']]
    if not models:models=[product(p,aliases,True)for p in all_products]
    if not models or len({p['code']for p in models})!=len(models):raise ValueError('Missing or duplicate model')
    return dict(**event,models=models)

def moment_rate(body,manifest,scalar):
    """Reduce a verified USGS .mr to equal-time means; keep extrema from original samples."""
    raw=body.encode('ascii')
    if (len(raw)!=manifest['length'] or
        base64.b64encode(hashlib.sha256(raw).digest()).decode()!=manifest['sha256']):
        raise ValueError('Unverified moment-rate file')
    lines=body.splitlines()
    if len(lines)<5:raise ValueError('Short moment-rate file')
    native=lines[0].startswith('dt:')
    if native:
        # Older USGS Moment_Rate headers say [Nm]. Keep only curves whose
        # integral over seconds agrees with the independently posted M0.
        if ' '.join(lines[1].split()) not in ('Time[s] Moment_Rate [Nm/s]','Time[s] Moment_Rate [Nm]'):
            raise ValueError('Unknown moment-rate units')
        dt=float(lines[0].split(':',1)[1]);scale=1
        lines=lines[2:]
    else:
        # Historical numeric files have no header. Require a zero start,
        # uniform time sampling and the dyn cm to N m ratio to agree with M0.
        # The plot is relative, never an absolute amplitude.
        dt=float(lines[1].split()[0]);scale=1e-7
    if not 0<dt<=10:raise ValueError('Bad sample interval')
    rate=[]
    for n,line in enumerate(lines):
        if not line.strip():raise ValueError('Empty sample in moment-rate file')
        t,v=map(float,line.split());v*=scale
        if not abs(t-n*dt)<min(dt*.51,.0051) or not 0<=v<1e25:
            raise ValueError('Invalid moment-rate series')
        rate.append(v)
    total=math.fsum(rate)
    if not total or not scalar>0 or not .95<total*dt/scalar<1.05:
        raise ValueError('Integrated moment inconsistent with model')
    low=high=None;cum=0
    for i,value in enumerate(rate):
        cum+=value
        if low is None and cum>=total*.05:low=i
        if cum>=total*.95:
            high=i;break
    peak=max(rate)
    # Do not fill the plot with thousands of seconds of trailing padding.
    last=max(i for i,v in enumerate(rate) if v>=peak*1e-5)
    rate=rate[:max(high+1,last+2)]
    bins=min(len(rate),112)
    samples=[]
    for i in range(bins):
        v=rate[i*len(rate)//bins:(i+1)*len(rate)//bins]
        samples.append(round(sum(v)/len(v)/peak*1000))
    return dict(t5=round(low*dt,3),t95=round(high*dt,3),duration=round((high-low)*dt,3),
                end=round((len(rate)-1)*dt,3),peak=peak,at=round(rate.index(peak)*dt,3),
                trace=samples,header=native)

def url(model,name):
    if name not in model['files'] or (name not in PRODUCTS and not ARCHIVE.fullmatch(name)):
        raise ValueError('Unknown filename')
    return prefix(model['code'],model['version'],model['pdl'])+name

def add_traces(record,body,previous,loader):
    old={(v['code'],v['version']):v['rate'] for v in previous.get('models',[]) if 'rate'in v}
    products={p['code']:p for p in body['properties']['products']['finite-fault']}
    for m in record['models']:
        if 'moment_rate.mr' not in m['files']:continue
        key=m['code'],m['version']
        if key in old:
            m['rate']=old[key]
            continue
        p=products[m['code']]
        manifest=p['contents']['moment_rate.mr']
        scalar=p['properties'].get('scalar-moment')
        if scalar and float(scalar)>0 and manifest.get('sha256') and 0<manifest['length']<4_000_000:
            m['rate']=moment_rate(loader(m),manifest,float(scalar))

def update_finite(probe,result,deep=False):
    """Prioritise departures from the last ComCat update timestamp, then rotate.

    A missing source must not wipe the archive. A complete inventory can
    retire a withdrawn product. One broken detail page only affects that event.
    """
    catalog=inventory(get(USGS,dict(format='geojson',producttype='finite-fault',
                        starttime='2010-01-01',limit=MAX_RESULTS),timeout=28,attempts=2,size=5_000_000))
    cache={v['id']:v for v in jsonlines(ROOT/'models.jsonl')}
    if (len(catalog)<max(160,.97*len(cache)) or
        len(catalog.keys()&cache.keys())<.97*len(cache)):
        raise ValueError('Short USGS finite-fault list')
    cache={k:v for k,v in cache.items() if k in catalog}
    probe.accept([],len(catalog))
    pending=[v for k,v in catalog.items() if k not in cache or cache[k]['updated']<v['updated']]
    urgent=sorted(pending,key=lambda r:(r['id']not in cache,r['t']),reverse=True)
    # Give each revised timestamp its own rotation key. Refresh older records
    # in a separate ring so frequent small checks cannot reset daily progress.
    cursor=probe.previous.get('priority',{}).get('history','')
    waiting={v['id'] for v in urgent}
    def queue():
        nonlocal cursor
        limit=6 if deep else 3
        yield from probe.batches(urgent,limit,lambda v:(v['id'],v['updated']),priority=2)
        if deep and len(urgent)<limit:
            ring=sorted(catalog.keys()-waiting,key=lambda k:(k<=cursor,k))
            for key in ring[:limit-len(urgent)]:
                cursor=key
                yield catalog[key]
    deadline=time.monotonic()+(155 if deep else 91)
    def load(path,raw=False):
        if time.monotonic()>deadline:raise TimeoutError('Product refresh budget')
        time.sleep(1.8)
        return get(path,text=raw,timeout=22,attempts=1,size=5_000_000 if raw else 12_000_000)
    errors=0
    for wanted in queue():
        key=wanted['id']
        try:
            body=load(DETAIL+key+'.geojson')
            record=details(body,wanted)
            previous=cache.get(key,{})
            if record['updated']<previous.get('updated',0):raise ValueError('Older USGS event')
            cache[key]=record
            # A plot is optional. Keep verified links even if a curve is not usable.
            add_traces(record,body,previous,lambda m:load(url(m,'moment_rate.mr'),True))
            probe.accept([])
        except (TimeoutError,RateLimited)as exc:
            probe.issue(exc);break
        except Exception as exc:
            probe.issue(exc);errors+=1
            if errors>=3:break
    probe.priority=dict(history=cursor,pending=sum(k not in cache or cache[k]['updated']<v['updated'] for k,v in catalog.items()))
    result['models']=sorted(cache.values(),key=lambda r:r['id'])

def commit(result):
    regional_models.commit(result)
    strongmotion.commit(result)
    coseis.commit(result)
    geodata.commit(result)
    gnss_offsets.commit(result)
    for name in ('models','comet'):
        if name in result:save(ROOT/(name+'.jsonl'),result[name])

def generate(events):
    known={s['id']:(e['id'],s) for e in events if (s:=e['solutions'].get('usgs'))}
    by={};summary={};models=[]
    for kind in ('comet','models'):
        items=list(jsonlines(ROOT/(kind+'.jsonl')))
        if len({r['id']for r in items})!=len(items):raise ValueError('Duplicate product ID')
        n=0
        for r in items:
            if r['id']not in known:continue
            i,s=known[r['id']]
            if not same(r,s):continue
            n+=1
            row=by.setdefault(i,{})
            if kind=='comet':row['comet']=r['id']
            else:
                row['finiteModels']=r['models']
                models+=r['models']
        summary[kind]={'indexed':len(items),'matched':n}
    summary.update(regional_models.generate(events,by))
    summary['esm']=strongmotion.generate(events,by)
    summary['coseis']=coseis.generate(events,by)
    summary.update(geodata.generate(events,by))
    summary[gnss_offsets.SOURCE]=gnss_offsets.generate(events,by)
    summary['archives']=sum(bool(v.get('archive'))for v in models)
    summary['solutions']=len(models)-summary['archives']
    summary['curves']=sum('rate'in v for v in models)
    summary['files']=dict(Counter(f for v in models if not v.get('archive') for f in v['files']))
    summary['key']=hashlib.sha256(pack(by).encode()).hexdigest()[:14]
    return summary,by

def validate(events,meta,site):
    from fetch import read
    expected,by=generate(events)
    assert expected==meta and expected['comet']['matched']>=400 and expected['models']['matched']>=160
    assert expected['curves']<=expected['solutions']
    for i,products in by.items():
        page=read(site/'e'/str(i)/'info.json')['event']
        assert all(page[name]==value for name,value in products.items())
        if 'comet'in products:assert ID.fullmatch(products['comet'])
        for m in products.get('finiteModels',[]):
            assert ID.fullmatch(m['code']) and type(m['version']) is int and type(m['pdl']) is bool
            assert m['files'] and (all(ARCHIVE.fullmatch(f)for f in m['files']) if m.get('archive') else set(m['files'])<=set(PRODUCTS))
            if rate:=m.get('rate'):
                assert 0<=rate['t5']<=rate['t95']<=rate['end'] and rate['peak']>0 and 0<=rate['at']<=rate['end']
                assert abs(rate['duration']-(rate['t95']-rate['t5']))<.002
                assert 1<=len(rate['trace'])<=112 and all(type(v)is int and 0<=v<=1000 for v in rate['trace'])
