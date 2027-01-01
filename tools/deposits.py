"""DataCite research objects, independent of journal and citation counts.

Public metadata only. Keep raw response pages in the private cache. An annual
snapshot advances only on unique DOI reconciliation, never on guessed page counts.
"""
from __future__ import annotations
from pathlib import Path
import argparse,gzip,hashlib,json,re,time
from fetch import CACHE,CONFIG,get,read,write,pack,asdate,iso,now
from metadata import doi
API='https://api.datacite.org/dois'
FIELDS='doi,titles,creators,publisher,publicationYear,types,descriptions,dates,relatedIdentifiers,container,created,state,url,subjects,version'
TITLES='earthquake OR earthquakes OR aftershock OR aftershocks OR foreshocks OR coseismic OR postseismic OR interseismic OR tsunami OR tsunamis OR megathrust OR tsunamigenic OR seismogeodesy OR seismogeodetic OR seismograms OR "seismic waveforms" OR "fault slip" OR "slow slip" OR "slip distribution" OR "slip deficit" OR "fault rupture" OR "rupture process" OR "dynamic rupture" OR "finite fault" OR "source time function" OR "moment tensor" OR "focal mechanism" OR "back projection" OR "source inversion" OR "seismic source" OR "rupture models" OR "rupture propagation" OR "strong motion" OR "ground motion" OR "地震" OR "震源" OR "海啸" OR "同震"'
DESCRIPTIONS='coseismic OR postseismic OR aftershocks OR megathrust OR seismogeodesy OR "earthquake rupture" OR "tsunami source" OR "tsunami waveform" OR "tsunami simulation" OR "tsunami observations" OR "fault slip" OR "fault rupture" OR "dynamic rupture" OR "finite fault" OR "earthquake source" OR "earthquake catalogue" OR "earthquake catalog" OR "moment tensor" OR "source time function" OR "focal mechanisms"'
TOPICS='(titles.title:('+TITLES+') OR subjects.subject:('+TITLES+') OR descriptions.description:('+DESCRIPTIONS+'))'
KINDS='types.resourceTypeGeneral:(Dataset OR Model OR Collection OR Text OR Software OR Other OR Workflow OR ComputationalNotebook OR Report OR Preprint)'
QUERY=KINDS+' AND '+TOPICS

# Match a DOI namespace AND publisher. A Zenodo upload is a deposit, not
# evidence of journal review, even when the depositor calls it an article.
from metadata import fold,text
REPOS={
 '10.5281/zenodo.':('Zenodo',),
 '10.1594/pangaea.':('PANGAEA',),
 '10.5880/':('GFZ Data Services','GFZ German Research Centre for Geosciences'),
 '10.13127/':('Istituto Nazionale di Geofisica e Vulcanologia (INGV)','INGV'),
 '10.5066/':('U.S. Geological Survey','USGS'),
 '10.17611/':('Seismological Facility for the Advancement of Geoscience','IRIS Data Management Center','EarthScope Consortium'),
 '10.7914/':('International Federation of Digital Seismograph Networks',),
 '10.7283/':('Geodetic Facility for the Advancement of Geoscience','UNAVCO','EarthScope Consortium'),
 '10.7289/':('NOAA National Centers for Environmental Information','NOAA National Geophysical Data Center'),
 '10.5069/':('OpenTopography',),
 '10.17603/':('DesignSafe-CI','DesignSafe'),
 '10.22002/':('CaltechDATA','Caltech'),
 '10.7910/dvn/':('Harvard Dataverse',),
 '10.17632/':('Mendeley Data','Mendeley'),
 '10.21979/n9/':('DR-NTU (Data)',),
 '10.57760/':('Science Data Bank','ScienceDB'),
 '10.57841/':('辽宁省科学数据服务管理中心',),
 '10.6086/':('Dryad',),
 '10.7280/':('Dryad',),
 '10.7291/':('Dryad',),
 '10.25349/':('Dryad',),
 '10.5061/dryad.':('Dryad','Dryad Digital Repository'),
 '10.4121/':('4TU.ResearchData','4TU.Centre for Research Data'),
 '10.6084/m9.figshare.':('figshare',),
}
HOLDERS={prefix:{fold(n) for n in names}for prefix,names in REPOS.items()}
EXTRA_TYPES={'Collection','Software','Text','Model','Other','ComputationalNotebook','Workflow'}
def repository(key,publisher):
    base=next((k for k in HOLDERS if key.startswith(k)),'')
    return bool(base and fold(publisher or '') in HOLDERS[base])

# Method, phenomenon or data product in the original title. A place name,
# a deposit's subject label or an AI summary alone cannot supply this evidence.
PHYSICS=re.compile(r"""\b(?:
(?:micro|paleo|mega|great|slow|induced|laboratory)?earthquakes?|foreshocks?|aftershocks?|mainshocks?|seismicity|
(?:earthquake|seismic|seismological|tsunami|teleseismic|seismogeodetic|strong\ motion)\ (?:catalog\w*|sources?|stations?|signals?|waves?|waveforms?|data|recordings?|networks?|arrays?|events?|tomograph\w*|inversions?|velocity|tremor|sequences?|ruptures?)|
tsunamis?|tsunamigenic|megathrust\w*|(?:co|post|inter|pre)seismic|seismogeod\w*|paleoseism\w*|
(?:fault|aseismic|seismic|slow|coseismic)\ (?:slip|creep|lock\w*|coupling|rupture\w*|activity)|afterslip|moment\ tensors?|
fault\ (?:geometry|displacements?|deformation|connectivity)|surface\ slip\ distributions?|focal\ mechanisms?|(?:dynamic|kinematic)\ rupture\w*|finite\ fault\w*|
seismic\ moment|(?:crustal|geodetic|tectonic)\ (?:deformation|displacements?|velocity|strain)|source\ time\ functions?
)\b|地震波|同震|震后形变|余震|断层滑动|震源反演|海啸""",re.X)
MATERIAL=re.compile(r"""\b(?:
data(?:set)?s?|catalog\w*|inventor(?:y|ies)|database\w*|models?|waveforms?|time\ series|seismograms?|
hypocent\w*|rupture\ (?:propagation|process\w*|dynamics)|slip\ (?:models?|distributions?|rates?|inversions?|weighted)|
source\ (?:models?|time\ functions?|inversions?)|simulations?|records?|observations?|measurements?|velocit(?:y|ies)|
displacements?|deformation|finite\ faults?|relocation\w*|moment\ tensors?|focal\ mechanisms?|stress\ (?:drops?|changes?)|
gnss|insar|dinsar|seismic\ (?:networks?|arrays?|stations?)|tide\ gauges?|dart|swot|strong\ motion
)\b|波形|位移场|数据|模型|目录|反演""",re.X)
EXCLUDE=re.compile(r"""\b(?:
(?:supporting|supplementary|additional)\ (?:figure|table|text|info\w*)|(?:table|figure|appendix)\ [a-z]?\d+|
news|public\ opinion|public\ health|press\ release|earthquake\ victims?|earthquake\ damage\ assessment|social\ media|
historical\ photographs?|disaster\ response|economic\ (?:damage|loss\w*)|evacuation|tsunami\ drills?|diseases?|injuries|
patient\w*|building\ damage|structures?\ subjected|shake\ table|socioeconomic\w*|mental\ health|vulnerability\ of\ buildings?|
steel\ (?:frames?|buildings?|columns?)|seismic\ design|reinforced\ concrete|bridge\ damage|buildings?|structural\ health|
frame\ structures?|emergency\ (?:management|response)|earthquake\ prediction\ by|tkqe\w*|quantum\ consciousness|
planetary|astronomical|asteroids?|moonquakes?|marsquakes?|climate\ change|water\ supply|pandemic\ impacts?
)\b|医学|心理|救援|混凝土|抗震设防|建筑抗震|房屋震害""",re.X)
FILE=re.compile(r'\b(?:files?|folders?|directories|datasets?|script[s]?|input data|input parameters|waveforms?|slip models?|grids?|source code|simulation results|netcdf|miniseed|mseed|geojson|csv|hdf5|matlab|ascii|sac format)\b|数据集|文件|工作流')
EVIDENCE=re.compile(r'\b(?:contains?|includes?|comprises?|provides?|corresponds? to|consist[s]? of|available|repository|archive|supplement|reproduce|reproducing|used in|underlying|accompanying|associated with|supporting|stored|download|directory|files?|folder|package|code for|to compute)\b|提供|包含|存储')
OUTPUT=re.compile(r'\b(?:data(?:set)?s?|models?|simulations?|scripts?|files?|code|software|inversion|workflow|catalog\w*|results|toolkit|package|notebook)\b|资料|模型|数据集')
# Skip forecast claims without reusable measurements and unassociated
# products for a single tensor. GCMT solutions have their own event directory.
UNSUITABLE=re.compile(r"""\b(?:
earthquake\ prediction(?:s|\ model|\ ai)?|predicting\ earthquakes|proprietary\ earthquake|earthquake\ precursors?|sr\ geo\ poc|tkqe\w*|
postdisaster|intrastate\ violence|post\ disaster|economic\w*|social\ media|political\w*|social\ impact|posttraumatic|
mechanistic\ claims\ in\ post\ earthquake\ papers|runout\ volume\ of\ dam\ break|annualized\ loss\w*|tsunami\ loss\w*|loss\ of\ containment|bridges?\ (?:subjected|design|under)|earthquake\ bridge|
emergency\ (?:plan\w*|response)|railway\ bridges?|tank\ farm|building\ damage|buildings?\ surveyed\ after|healthcare|hospitals?|post\ tsunami\ disaster\ land\ use|
reinforced\ concrete\ (?:buildings?|beams?)|prophec\w*|therapy|tourism|relief\ distribution|population\ exposure|life\ loss|
cultural\ heritage|mortality|fatalities|insurance|supply\ chain|damage\ to\ buildings?|empirical\ fragility|ground\ motion\ selection
)\b|地震预测模型|死亡人数|人员伤亡|医疗卫生|经济损失""",re.X)
# Non-journal uploads can use earthquake vocabulary to advertise a forecast
# service, an unrelated social endpoint, or an untestable universal theory.
UNVERIFIED=re.compile(r"""(?:\bicgps\b|taiji unified|gyroscopic precession sweep|太极统一场|slbf seismic|fibonacci phase transitions|occupancy entropy.{0,20}wcm|foreign home buyers|damage explorer for the database|deprem gpt|^[^ ]* *amendment [clxiv]{3,}|quantum consciousness|home buyers and seismic|political competition|clinical outcomes|market prices|housing prices|unified field theory|earthquake prophet|spectral numerology|sacred geometry)""")
def unverified_claim(key,title):
    return key.startswith('10.5281/zenodo.') and bool(UNVERIFIED.search(fold(text(title,850,title=True))))

def unsuitable(key,title):
    t=fold(text(title,850,title=True))
    if key.startswith('10.17611/dp/') and t.startswith('moment tensor for '):return True
    return bool(UNSUITABLE.search(t))

def additional(key,publisher,typ,title,authors,description):
    """Only promote a non-dataset if the deposit explicitly describes its files."""
    if not authors or not repository(key,publisher):return False
    if typ not in EXTRA_TYPES and not (typ=='Dataset' and '.figshare.'in key):return False
    t=fold(text(title,850,title=True));a=fold(text(description,7200))
    if typ=='Collection' and key.startswith('10.1594/pangaea.') and not EXCLUDE.search(t):
        return bool(PHYSICS.search(t) and MATERIAL.search(t) and len(a)>=100 and
                    re.search(r'\b(?:station[s]?|waveforms?|catalog\w*|datasets?)\b',a))
    if not PHYSICS.search(t) or EXCLUDE.search(t) or not OUTPUT.search(t):return False
    if not (len(a)>=75 and EVIDENCE.search(a) and FILE.search(a)):return False
    if typ in ('Text','Other') and not re.search(r'\b(?:files?|folders?|scripts?|source code|repository|directory|csv|netcdf|miniseed|download)\b|数据文件',a):return False
    return True

def topic(p):
    """Strict eligibility for data without a verified single event."""
    if p.get('kind')!='data' or 'DataCite' not in p.get('sources',()) or not p.get('authors'):return False
    key=p.get('id','')
    if not key or doi(key)!=key or not repository(key,p.get('journal')):return False
    typ=p.get('depositType')
    if typ not in EXTRA_TYPES|{'Dataset'}:return False
    t=fold(p.get('title',''))
    if unsuitable(key,t) or len(t)<19 or EXCLUDE.search(t):return False
    if not (PHYSICS.search(t) and MATERIAL.search(t) or
            re.search(r'\b(?:gps|cgps|gnss) (?:daily |high rate )?(?:position |displacement )time series\b',t)):return False
    # Individual station/time slices should not dominate a topic feed.
    if re.search(r'\b(?:sv\d+|ps\d+|station [a-z0-9]{2,6} (?:component|channel)|tls u \d+|drill site|sediment core at|runup measurement at|photograph|poster|presentation|lecture|minutes of)\b',t):return False
    if key.startswith('10.1594/pangaea.') and not re.search(r'\b(?:models?|catalog\w*|time series|compilation|database|collection|inventory|inversion)\b',t):return False
    return True

# Keep the high-volume title feed independent. Search deposits, software
# and descriptions in a second lane so they cannot crowd out preprints.
RECENT='types.resourceTypeGeneral:(Dataset OR Model OR Collection OR Software OR Other OR Text OR ComputationalNotebook OR Workflow)'
# Language-specific aliases and common abbreviations are in update.DC_BASE.
SECONDARY='(titles.title:('+TITLES+') OR subjects.subject:('+DESCRIPTIONS+') OR descriptions.description:('+DESCRIPTIONS+'))'
def cursor_after(response,used):
    """Use only the token. Never send a request to a server-supplied URL."""
    from urllib.parse import urlsplit,parse_qs
    link=response.get('links',{}).get('next','')
    if not isinstance(link,str) or len(link)>65536:return ''
    try:
        parts=urlsplit(link)
        tokens=parse_qs(parts.query,max_num_fields=80).get('page[cursor]',[])
    except ValueError:return ''
    if (parts.scheme!='https' or parts.netloc!='api.datacite.org' or
            parts.path.rstrip('/')!='/dois' or len(tokens)!=1):return ''
    token=tokens[0]
    if not token or token in used or len(token)>4096:return ''
    used.add(token)
    return token

def paged_result(fetch_page,before,expected,size,budget,tries=3):
    """Retry an internally short HTTP 200 using the very same time bounds.

    Totals can also fall mid-request. Do not declare a smaller page complete
    after the same query advertised more records. HTTP 429 propagates.
    """
    best=None;high=expected
    for attempt in range(tries):
        if attempt:
            pause=3*attempt
            if time.monotonic()+pause>=budget:break
            time.sleep(pause)
        response=fetch_page()
        total=response['meta']['total'];items=response['data']
        if type(total)!=int or total<0 or not isinstance(items,list):
            raise ValueError('Malformed DataCite page')
        if expected is not None and total>expected:
            return response,'changed deposit count'
        if high is None or total>high:high=total
        if total==high and len(items)==min(size,high-before):
            return response,''
        if best is None or len(items)>len(best['data']):best=response
    return best,('changed deposit count' if best['meta']['total']!=high else 'incomplete page')

def window(probe,field,start,end,budget,limit=8):
    if field not in ('created','updated'):raise ValueError('Invalid field')
    q=f'{field}:[{start}T00:00:00Z TO {end}] AND {RECENT} AND {SECONDARY}'
    # If newly indexed records enter the previously fixed time window,
    # re-start the cursor rather than mixing pages from different snapshots.
    # Restart once without lowering the number of identifiers owed.
    page_size=200
    base={'query':q,'page[size]':page_size,'fields[dois]':FIELDS+',updated'}
    def request(cursor):
        return get(API,{**base,'page[cursor]':cursor},timeout=42,attempts=2,size=20_000_000)
    cursor_window(probe,request,field,start+'T00:00:00Z',end,budget,page_size,limit,data_only=True)


def cursor_window(probe,request,field,start,end,budget,page_size,limit,*,data_only=False):
    """Keep one fixed cutoff, one complete snapshot and one bounded restart.

    Do not mix the first half of one cursor with the second half of another.
    Retain the last successful watermark on short, unstable or missing pages.
    """
    from metadata import datacite
    minimum=0
    for attempt in range(2):
        seen=set();target=None;pending=[];cursor='1';used={cursor}
        def emit():
            for converted,n in pending:
                probe.accept(converted,n)
            pending.clear()
        try:
            for _ in range(limit):
                if time.monotonic()>=budget:
                    probe.issue('transfer budget');return
                page,issue=paged_result(lambda:request(cursor),len(seen),target,page_size,budget)
                observed=page['meta']['total']
                if target is not None and observed!=target:
                    if not attempt and time.monotonic()+3<budget:
                        minimum=max(observed,target)
                        pending.clear()
                        time.sleep(3)
                        break
                    probe.issue('changed deposit count');return
                if observed<minimum:
                    probe.issue('changed deposit count');return
                target=observed
                items=page['data'];converted=[]
                for row in items:
                    k=identity(row)
                    stamp=row['attributes'].get(field)
                    if k in seen or not stamp or not start<=iso(asdate(stamp))<=end:
                        probe.issue('inconsistent deposit page');return
                    seen.add(k)
                    p=datacite(row)
                    if p and (not data_only or p['kind']=='data'):converted.append(p)
                if len(seen)>target:
                    probe.issue('excess deposit rows');return
                pending.append((converted,len(items)))
                if issue:
                    probe.issue(issue);return
                if len(seen)==target:
                    probe.queries.append(field+' '+start[:10]+' – '+end[:10]);return
                cursor=cursor_after(page,used)
                if not cursor:
                    probe.issue('missing deposit cursor');return
                time.sleep(2)
            else:
                probe.issue('deposit page limit');return
        finally:
            emit()
    probe.issue('changed deposit count')

def monitor(probe,deep=False):
    end=iso(now())
    stop=time.monotonic()+155
    window(probe,'created',probe.start(3),end,stop)
    if deep and not probe.problems:
        time.sleep(2)
        window(probe,'updated',probe.start(2),end,stop)

def identity(row):
    a=row.get('attributes')or {}
    key=doi(a.get('doi'))
    if not key or key!=doi(row.get('id')) or a.get('state')!='findable':
        raise ValueError('DataCite identity mismatch')
    return key

REPORT=CONFIG/'deposit-audit.json'

def request(year,until,page_size):
    q=QUERY+f' AND publicationYear:{year} AND created:[* TO {until}]'
    return {'query':q,'page[size]':page_size,'sort':'created','fields[dois]':FIELDS}

def label_of(args):
    return hashlib.sha256(pack(args).encode()).hexdigest()[:16]

def reconcile(grouped,until,size):
    """Use only complete years. Do not expose raw author metadata or text."""
    years=[]
    seen=set()
    for year,ids in sorted(grouped.items()):
        if seen.intersection(ids):raise ValueError('Duplicate DOI across archive years')
        seen.update(ids)
        years.append(dict(year=year,records=len(ids),pages=max(1,(len(ids)+size-1)//size),
                          query=label_of(request(year,until,size)),
                          doiSha256=hashlib.sha256(('\n'.join(sorted(ids))+'\n').encode()).hexdigest()))
    report=dict(cutoff=until,pageSize=size,query=QUERY,years=years,total=len(seen))
    summary(report)
    return report

def summary(report):
    """Check a fixed DataCite snapshot without depending on live API availability."""
    until=report['cutoff'];size=report['pageSize'];years=report['years']
    if (not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ',until) or asdate(until)>now()
            or type(size)!=int or not 1<=size<=1000 or report['query']!=QUERY or not years):
        raise ValueError('Invalid deposit audit')
    for y,row in enumerate(years,2010):
        n=row['records']
        if (row['year']!=y or y>asdate(until).year or type(n)!=int or n<0 or
            type(row['pages'])!=int or row['pages']!=max(1,(n+size-1)//size) or
            row['query']!=label_of(request(y,until,size)) or
            not re.fullmatch('[a-f0-9]{64}',row['doiSha256'])):
            raise ValueError(f'Invalid deposit receipt for {y}')
    if sum(r['records']for r in years)!=report['total']:raise ValueError('Invalid deposit total')
    return dict(start=2010,through=years[-1]['year'],cutoff=until,records=report['total'],
                pages=sum(r['pages'] for r in years))

def archive(folder,year,until,page_size=500,retries=3):
    if not 2000<=year<=now().year or asdate(until)>now() or not 1<=page_size<=1000 or not 1<=retries<=8:
        raise ValueError('Invalid snapshot window')
    base=request(year,until,page_size)
    label=label_of(base)
    root=folder/f'{year}-{label}'
    root.mkdir(exist_ok=True,parents=True)
    mark=root/'verified.json'
    prior=read(mark) if mark.exists() else None
    rows={};total=None;cursor='1';pages=0;seen=set();digests=[]
    while cursor and cursor not in seen:
        pages+=1;seen.add(cursor)
        path=root/(str(pages)+'.json.gz')
        args={**base,'page[cursor]':cursor}
        if prior is not None and not path.exists():
            raise ValueError('Missing sealed DataCite page')
        if path.exists():
            blob=path.read_bytes()
            if prior is not None and (pages>len(prior['digests']) or
                    hashlib.sha256(blob).hexdigest()!=prior['digests'][pages-1]):
                raise ValueError('DataCite page changed after verification')
            cached=json.loads(gzip.decompress(blob))
            if cached.get('params')!=args:raise ValueError('Different query in cache')
            page=cached['page']
        else:
            time.sleep(3)
            # A truncated response sometimes has HTTP 200 and no next link.
            # Retry that page without advancing the cursor or saving it.
            for retry in range(retries):
                page=get(API,args,timeout=80,attempts=2,size=56_000_000)
                n=page['meta']['total'];items=page['data']
                if (total is None or total==n) and len(items)==min(page_size,n-len(rows)) and (
                        len(rows)+len(items)==n or page.get('links',{}).get('next')):break
                print(iso(now()),'inconsistent page',year,pages,len(items),n,flush=True)
                if retry==retries-1:raise ValueError('Incomplete DataCite response')
                time.sleep(4+retry*5)
            blob=gzip.compress(pack({'params':args,'page':page}).encode(),3)
        expected=page['meta']['total']
        if type(expected)!=int or expected<0 or (total is not None and expected!=total):
            raise ValueError('DataCite count changed, retry this year in a new snapshot')
        total=expected
        if len(page['data'])!=min(page_size,total-len(rows)):
            raise ValueError('Short cached DataCite response')
        for row in page['data']:
            k=identity(row);obj=row['attributes']
            if (k in rows or str(obj.get('publicationYear'))!=str(year) or
                not obj.get('created') or asdate(obj['created'])>asdate(until)):
                raise ValueError('Duplicate or out-of-range DataCite row '+k)
            rows[k]=row
        if len(rows)>total:raise ValueError('Too many DataCite records')
        if len(rows)<total:
            from urllib.parse import urlsplit,parse_qs
            link=page.get('links',{}).get('next','')
            cursor=parse_qs(urlsplit(link).query).get('page[cursor]',[''])[0]
            if not cursor or cursor in seen or not page['data']:
                raise ValueError('Missing DataCite cursor')
        if not path.exists():
            tmp=path.with_suffix('.tmp')
            tmp.write_bytes(blob);tmp.replace(path)
            print(iso(now()),'DataCite',year,pages,len(rows),total,flush=True)
        digests.append(hashlib.sha256(blob).hexdigest())
        if len(rows)==total:break
    if total!=len(rows):raise ValueError('Incomplete DataCite window')
    receipt=dict(year=year,total=total,cutoff=until,query=label,digests=digests)
    if mark.exists() and read(mark)!=receipt:raise ValueError('DataCite snapshot changed')
    if not mark.exists():write(mark,receipt)
    return rows

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,default=CACHE/'deposits')
    parser.add_argument('--start',type=int,default=2010)
    parser.add_argument('--through',type=int,default=now().year)
    parser.add_argument('--cutoff',required=True,help='fixed ISO UTC cutoff, for example 2026-12-30T06:00:00Z')
    parser.add_argument('--rows',type=int,default=500)
    parser.add_argument('--attempts',type=int,choices=range(1,9),default=3,
                        help='maximum attempts per short page, never retry HTTP 429')
    parser.add_argument('--keep-going',action='store_true',help='continue other years after an incomplete window')
    parser.add_argument('--publish',action='store_true',help='record a complete 2010-to-cutoff audit after all checks')
    o=parser.parse_args();failed=[];grouped={}
    if not 2000<=o.start<=o.through<=asdate(o.cutoff).year:
        parser.error('Years must be within 2000 and the cutoff year')
    if o.publish and (o.start!=2010 or o.through!=asdate(o.cutoff).year):
        parser.error('Only complete annual runs from 2010 to the cutoff can be published')
    for y in range(o.through,o.start-1,-1):
        try:
            rows=archive(o.cache,y,o.cutoff,o.rows,o.attempts)
            grouped[y]=set(rows)
            print(iso(now()),'verified',y,len(rows),flush=True)
        except (ValueError,OSError) as ex:
            if not o.keep_going:raise
            print(iso(now()),'incomplete',y,str(ex)[:96],flush=True);failed.append(y)
    if failed:raise SystemExit('Incomplete years: '+str(failed))
    if o.publish:
        audit=reconcile(grouped,o.cutoff,o.rows)
        prior=read(REPORT)
        if prior and (asdate(prior['cutoff'])>asdate(o.cutoff) or
                      prior['cutoff']==o.cutoff and prior!=audit):
            raise ValueError('Refusing to replace a newer or conflicting snapshot')
        write(REPORT,json.dumps(audit,ensure_ascii=False,indent=2))
        print(summary(audit))
