"""Refresh public datasets. Independent checkpoints; never clear records on a source outage."""
from __future__ import annotations
from library import *
from ocean import hazard
from fetch import quakes as earthquake_query
from china import cast_archive,cast_issue,soup,CAST,HEP,ISSUES,IEF,LOCAL_KEYS,issue_translation,whu_details,MissingWHUCitation,zg_details,publisher_details,institute,institutional_list,IEM_HOME,IEM_NAME,iem_records,iem_note
import concurrent.futures as cf
import fieldnotes
import dzyj,geodesy
import serials
import openaire
import europe_pmc
import observatories,source_products,sea_level,regional_models,strongmotion,coseis,geodata,gnss_offsets
import directories,isc_links,isc_cn
import scope_filter
import earth_archive
import usgs_works
import copernicus
import priority_doi
from dataclasses import dataclass,field
import argparse,hashlib
import supplement,bulletin,discover,sweeps,focus,cloud_plan,topics as topic_feed

FIELDS='DOI,title,abstract,author,container-title,published-online,published,created,type,relation,publisher,posted,update-to'
OA_FIELDS='id,doi,title,publication_date,authorships,primary_location,type,abstract_inverted_index,is_retracted,language'
CR='https://api.crossref.org/works'
JOURNAL_ROWS=serials.monitored_rows()
SOURCES={
    **geodata.SOURCES,
    'coseis':('NASA JPL · COSEIS 形变产品',coseis.CATALOG),
    'esm':('INGV / ORFEUS · ESM 强震动台站',strongmotion.HOST+'/esmws/flatfile/1/'),
    'nied':('NIED · 强震波形反演',regional_models.JAPAN),
    'nzslip':('GeoNet · 有限断层模型',regional_models.NZ+'/tree/main/rupture-models'),
    'comet':('COMET · LiCSAR 地震响应',source_products.EIDP),
    'finite':('USGS · 有限断层模型',source_products.DOCS),
    'geoscope':('IPGP · GEOSCOPE',directories.GEOSCOPE),
    'gfz':('GFZ · GEOFON','https://geofon.gfz.de/eqinfo/'),
    'gcmt':('Global CMT · CMTSOLUTION','https://www.globalcmt.org/CMTsearch.html'),
    'isc':('ISC · 震例书目','https://www.isc.ac.uk/event_bibliography/bibsearch.php'),
    'isccn':('ISC × DOI · 中文期刊','https://www.isc.ac.uk/event_bibliography/bibsearch.php'),
    'iscdoi':('ISC × Crossref · DOI','https://doi.org/10.31905/EJ3B5LV6'),
    'usgs':('USGS · ComCat','https://earthquake.usgs.gov/earthquakes/search/'),
    'emsc':('EMSC · Seismic Portal','https://www.seismicportal.eu/'),
    'cenc':('中国地震台网','https://www.ceic.ac.cn/'),
    'nedc':('国家地震科学数据中心 · 境内速报',bulletin.PAGE+'?PAGEID=earthquake_subao'),
    gnss_offsets.SOURCE:('NGL · 地震 GNSS 位移产品',gnss_offsets.ROOT),
    'ngl':('NGL · GNSS 时间序列','https://geodesy.unr.edu/'),
    'pmel':('NOAA PMEL · 海啸专题',sea_level.PMEL),
    'dart':('NOAA NCEI · 海平面序列',sea_level.DART),
    'runups':('NOAA · 海啸观测点','https://doi.org/10.7289/V5PN93H7'),
    'waves':('NOAA · 历史海啸','https://doi.org/10.7289/V5PN93H7'),
    'significant':('NOAA · 显著地震','https://doi.org/10.7289/V5TD9V7K'),
    'venues':(f'Crossref · {len(JOURNAL_ROWS)} 种重点期刊','https://github.com/FuerYang0624/QuakeAtlas/blob/main/config/monitor.tsv'),
    'warehouse':(usgs_works.NAME,usgs_works.DOCS),
    'cr':('Crossref · 论文与预印本','https://www.crossref.org/documentation/retrieve-metadata/rest-api/'),
    'egujournals':('EGUsphere · Copernicus 四刊',copernicus.LISTS['egusphere']),
    'eadirect':('EarthArXiv · 预印本原站',earth_archive.FEED),
    'earth':('EarthArXiv · Crossref','https://eartharxiv.org/'),
    'oa':('OpenAlex','https://openalex.org/'),
    'europe':('Europe PMC · 综合刊与数据论文','https://europepmc.org/RestfulWebService'),
    'openaire':('OpenAIRE · 三刊摘要','https://graph.openaire.eu/'),
    'domestic':('国内期刊及海啸专刊 · OpenAlex','https://openalex.org/sources'),
    'thematic':('地震与海啸主题 · OpenAlex','https://openalex.org/topics/T10110'),
    'core':('地球物理期刊 · OpenAlex','https://openalex.org/sources'),
    'arxiv':('arXiv · API','https://arxiv.org/'),
    'geoatom':('arXiv · physics.geo-ph','https://rss.arxiv.org/atom/physics.geo-ph'),
    'dc':('DataCite','https://commons.datacite.org/'),
    'repositories':('DataCite · 观测与模型资料','https://commons.datacite.org/'),
    'jggs':(geodesy.NAME,geodesy.ARCHIVE),'dzyj':(dzyj.NAME,dzyj.HOME),'pku':(rapid.NAME,rapid.HOME),'iem':(IEM_NAME,IEM_HOME),**ISSUES,**fieldnotes.HOMES,'ief':('中国地震局地震预测研究所',IEF),
    'rotate':('重点震例回查 · Crossref','https://www.crossref.org/')}
@dataclass
class Probe:
    key:str
    previous:dict=field(default_factory=dict)
    rows:list=field(default_factory=list)
    total:int=0
    calls:int=0
    problems:list=field(default_factory=list)
    queries:list=field(default_factory=list)
    notices:dict=field(default_factory=dict)
    completed:list=field(default_factory=list)
    rotation:list=field(default_factory=list)
    deferred:bool=False
    priority:dict=field(default_factory=dict)
    periods:dict=field(default_factory=dict)
    regional:dict=field(default_factory=dict)
    next_quarter:int|None=None
    next_month:int|None=None
    version_after:str=''
    def batches(self,rows,limit,identifier,priority=1):
        """Try new entries early and rotate the rest, even on a failed detail request.

        The checkpoint contains opaque IDs, never a response body or raw URL.
        Consume an entry only when the caller actually starts its request.
        """
        byid={}
        for r in rows:
            key=hashlib.sha256(str(identifier(r)).encode()).hexdigest()[:20]
            byid.setdefault(key,r)
        live=list(dict.fromkeys(k for k in self.rotation if k in byid))
        unseen=[k for k in byid if k not in live]
        if not live:
            order=unseen
        else:
            # At most the first few newly listed titles jump the queue. Each
            # remaining title keeps its place as newer issues arrive.
            lead=min(priority,max(0,limit-1))
            order=unseen[:lead]+live+unseen[lead:]
        self.rotation=order.copy()
        for k in order[:limit]:
            self.rotation.append(self.rotation.pop(0))
            yield byid[k]
        if len(order)<=limit:self.rotation=[]
    def accept(self,data,n=None):
        data=[p for p in data if p]
        self.total+=len(data) if n is None else n
        self.rows.extend(data);self.calls+=1
    def issue(self,exc):
        if isinstance(exc,str):typ=exc
        elif isinstance(exc,err.HTTPError):typ='HTTP '+str(exc.code)
        elif isinstance(exc,RateLimited):typ='HTTP 429'
        else:typ=type(exc).__name__
        self.problems.append(typ)
        print(self.key,'-',typ,flush=True)
    def start(self,days=3):
        # Revisit recent deposits and extend the window after missed runs.
        then=now()-timedelta(days=days)
        if self.previous.get('success'):
            then=max(now()-timedelta(days=30),min(then,asdate(self.previous['success'])-timedelta(days=1)))
        return then.date().isoformat()
    def status(self):
        stamp=iso(now())
        state='ok' if self.calls and not self.problems else 'partial' if self.calls else 'failed'
        out=dict(checked=stamp,status=state,received=self.total,calls=self.calls)
        if self.deferred and not self.calls:
            out.update(status='deferred',checked=self.previous.get('checked'))
        if state=='ok':out['success']=stamp
        elif self.previous.get('success'):out['success']=self.previous['success']
        if self.problems:out['errors']=sorted(set(self.problems))[:6]
        if self.queries:out['queries']=self.queries
        if self.key=='core':
            marker=self.next_month if self.next_month is not None else self.previous.get('nextMonth')
            if marker is not None:out['nextMonth']=marker
        if self.key=='isc':
            out['nextQuarter']=self.next_quarter if self.next_quarter is not None else self.previous.get('nextQuarter',0)
        if self.key=='domestic':
            windows={**self.previous.get('regional',{}),**self.regional}
            if windows:out['regional']=windows
        if self.periods:out['periods']=self.periods
        elif self.previous.get('periods'):out['periods']=self.previous['periods']
        if self.priority:out['priority']=self.priority
        elif self.previous.get('priority'):out['priority']=self.previous['priority']
        return out
def seismic(probe):
    if probe.key=='cenc':
        rows=earthquake_query('cenc',None,None,0)
        probe.accept([r for r in rows if float(r['magnitude'])>=4.0],len(rows));return
    for m,cn in [(5.0,False),(4.5,True)]:
        try:
            data=earthquake_query(probe.key,probe.start(10),now().strftime('%Y-%m-%dT%H:%M:%S'),m,cn)
            probe.accept(data)
        except Exception as e:probe.issue(e)
        if not cn:time.sleep(1.8)
def bulletin_cn(p):
    # Latest 20 domestic shocks per page. Cover New Year and short outages.
    day=now().astimezone(BJ).date()
    first=max(p.start(10),'2000-01-01')
    for year in range(day.year,int(first[:4])-1,-1):
        until=None
        for _ in range(3):
            if p.calls:time.sleep(3.5)
            rows,n,_pages=bulletin.fetch_page(year,'china',4.0,until=until,attempts=1)
            p.accept(rows)
            if n<=20 or not rows:break
            earliest=min(r['time'][:10]for r in rows)
            if earliest<first:break
            if earliest==until:
                p.issue('dense day');break
            until=earliest
        else:p.issue('page limit')

def ncei(p):
    p.accept(hazard(p.key,now().year-1))
def noaa_stream(tasks,observations):
    """Share one request stream across NCEI products."""
    limited=False;first=True
    for key in ('significant','waves','runups','dart'):
        if key not in tasks:continue
        p=tasks[key]
        if limited:
            p.deferred=True
            continue
        if not first:time.sleep(2)
        first=False
        if key=='runups':safely(observatories.update_water,p,observations)
        elif key=='dart':safely(sea_level.update_files,p,observations)
        else:safely(ncei,p)
        limited='HTTP 429' in p.problems
def journal_queries(p,deep=False):
    """Browse journal deposits independently of words in the article title."""
    groups=[]
    seen=set()
    for line in JOURNAL_ROWS:
        _,keys=line.split('\t')
        if not keys.split():raise ValueError('Empty ISSN set')
        for key in keys.split():
            if key in seen:raise ValueError('Duplicate ISSN in journals.tsv')
            seen.add(key)
            digits=key.replace('-','')
            if (not re.fullmatch(r'[0-9]{4}-[0-9]{3}[0-9X]',key) or
                sum((8-index)*(10 if x=='X'else int(x))for index,x in enumerate(digits))%11):
                raise ValueError('Invalid ISSN in journals.tsv')
        groups.append(keys.split())
    # Read the three priority journals first, separately from high-volume
    # multidisciplinary titles. Check both registered forms of each ISSN.
    priority={key for _,keys in serials.VENUES.values() for key in keys}
    if not priority<=seen:raise ValueError('Missing priority ISSN')
    batches=[('GRL · EPSL · PNAS',sorted(priority))]
    main=[keys for keys in groups if '2045-2322' not in keys]
    for offset in range(0,len(main),20):
        keys=sorted({key for row in main[offset:offset+20]for key in row}-priority)
        if keys:batches.append((f'ISSN {offset+1}–{min(len(main),offset+20)}',keys))
    # Do not let a large multi-disciplinary source displace specialist titles.
    for keys in groups:
        if '2045-2322' in keys:batches.append(('Scientific Reports',sorted(keys)))
    for label,keys in batches:
        base=','.join('issn:'+v for v in keys)+',type:journal-article,'
        primary=keys==sorted(priority)
        revisions=p.previous.get('priority',{}).get('changes',{})
        retry=primary and (revisions.get('status') in ('failed','partial') or
            (revisions.get('through') and revisions['through']<(now().date()-timedelta(days=1)).isoformat()))
        for change in ([False,True] if deep or retry else [False]):
            span=priority_window(p,change) if primary else batch_window(p,base,change)
            yield dict(filters=base+span,depth=8,rows=250,label=label+(' Δ' if change else ''))

def batch_key(filters):
    # A changed list automatically gets a fresh window. The key is independent
    # of the display label or a later change of batch order.
    codes=sorted(v for v in filters.split(',') if v.startswith('issn:'))
    return hashlib.sha256(','.join(codes).encode()).hexdigest()[:16]+('-u' if 'from-update-date:' in filters else '-c')

def batch_window(p,base,change):
    today=now().date()
    attr='update' if change else 'created'
    prior=p.previous.get('periods',{}).get(batch_key(base+'from-'+attr+'-date:'),{})
    # Keep the first incomplete day, even if *other* journals finish. Do not
    # advance it if a request fails, the API truncates or the run runs out of time.
    cursor=prior.get('through')
    if cursor:
        step=int(cursor==prior.get('since') and cursor<today.isoformat())
        start=min(today,datetime.fromisoformat(cursor).date()+timedelta(days=step))
    elif prior.get('since'):
        start=datetime.fromisoformat(prior['since']).date()
    else:
        start=today-timedelta(days=2 if change or '2045-2322' in base else 4)
    if prior.get('failed') and prior.get('since'):
        start=datetime.fromisoformat(prior['since']).date()
    days=3 if '2045-2322' in base else 4
    if prior.get('failed'):
        days=max(0,(datetime.fromisoformat(prior['until']).date()-start).days//2)
    end=min(today,start+timedelta(days=days))
    return f'from-{attr}-date:{start},until-{attr}-date:{end}'

def journal_pass(p,params):
    k=batch_key(params['filters'])
    since,until=[v.split(':',1)[1] for v in params['filters'].split(',') if v.startswith(('from-','until-'))]
    state=dict(p.previous.get('periods',{}).get(k,{}))
    p.periods[k]=state
    state.update(attempted=iso(now()),since=since,until=until,failed=True)
    issues=len(p.problems)
    before=p.total
    cross(p,**params)
    if issues==len(p.problems):
        state.update(through=until,checked=iso(now()),received=p.total-before,failed=False)

def regular_plan(p,deep=False):
    specs=[]
    for q in journal_queries(p,True):
        if q['label'].startswith('GRL ·'):continue
        k=batch_key(q['filters'])
        old=p.previous.get('periods',{}).get(k,{})
        dates=[v.split(':',1)[1] for v in q['filters'].split(',') if v.startswith(('from-','until-'))]
        delta='from-update-date:' in q['filters']
        if not delta or deep or old:
            p.periods[k]=dict(old or {'since':dates[0],'until':dates[1]})
        # Failed and overdue deep batches are also eligible on ordinary runs.
        if not delta or deep or (old and (old.get('failed') or not old.get('through') or
                old['through']<(now().date()-timedelta(days=1)).isoformat())):
            specs.append(q)
    return sorted(specs,key=lambda q:(p.periods[batch_key(q['filters'])].get('attempted',''),
                                      'from-update-date:' in q['filters']))

def priority_window(p,change=False):
    """After an outage, scan from the last completed slice, not the last attempt."""
    recent=now().date()
    prior=p.previous.get('priority',{})
    previous=prior.get('changes',{}) if change else prior
    past=previous.get('through') or (previous.get('checked') or '')[:10]
    start=recent-timedelta(days=2 if change else 4)
    if past:
        start=min(start,datetime.fromisoformat(past).date()-timedelta(days=1))
    end=min(recent,start+timedelta(days=4 if change else 7))
    key='update' if change else 'created'
    return f'from-{key}-date:{start},until-{key}-date:{end}'

def priority_pass(p,params):
    """Report the current attempt independently of the last complete collection."""
    status=p.priority or dict(p.previous.get('priority',{}))
    p.priority=status
    revision='from-update-date:' in params['filters']
    if revision:
        status=dict(status.get('changes',{}))
        p.priority['changes']=status
    status.update(attempted=iso(now()),status='failed')
    before=len(p.rows)
    issues=len(p.problems)
    cross(p,**params)
    if len(p.problems)!=issues:
        if len(p.rows)>before:status['status']='partial'
        return
    days=[s.split(':',1)[1] for s in params['filters'].split(',') if s.startswith(('from-','until-'))]
    by_venue={key:set() for key in serials.VENUES}
    for row in p.rows[before:]:
        if code:=serials.venue(row):by_venue[code].add(row['id'])
    counts={code:len(ids)for code,ids in by_venue.items()}
    status.update(checked=iso(now()),status='ok',since=days[0],through=days[1],
                  received=sum(counts.values()),venues=counts)
    print('GRL EPSL PNAS ·',params['label'],days,counts,flush=True)

def cross(p,term='',filters='',depth=2,rows=260,cursor=True,label=''):
    notices_only='update-type:retraction' in filters.split(',')
    params={'rows':rows,'select':'DOI,title,update-to' if notices_only else FIELDS}
    if term:params['query.title']=term
    if filters:params['filter']=filters
    if cursor:params['cursor']='*'
    p.queries.append(label or term or ('10.31223' if 'prefix:' in filters else 'retraction notices'))
    seen=set()
    for page in range(depth):
        time.sleep(1.7)
        res=get(CR,params,timeout=28 if cursor else 24,attempts=2 if cursor or p.key=='rotate' else 1)
        a=res['message'];items=a['items']
        for v in items:p.notices.update(crossref_alerts(v))
        p.accept([] if notices_only else [crossref(v)for v in items],len(items))
        previous=len(seen)
        seen.update(v.get('DOI')for v in items if v.get('DOI'))
        if not cursor or len(seen)>=a['total-results']:break
        if previous==len(seen) or not a.get('next-cursor'):
            # A short, stalled cursor may reflect changing index counts. Confirm
            # once with a bounded first-page request for a small recent query.
            if (p.key in ('cr','venues','earth') and filters and a['total-results']<=rows and
                    (p.key=='earth' or page<depth-1)):
                confirmation={k:v for k,v in params.items()if k!='cursor'}
                time.sleep(2.1)
                verify=get(CR,confirmation,timeout=25,attempts=1)['message']
                other=verify['items']
                for v in other:p.notices.update(crossref_alerts(v))
                fresh_rows=[v for v in other if v.get('DOI') and v['DOI']not in seen]
                p.accept([] if notices_only else [crossref(v)for v in fresh_rows],len(fresh_rows))
                new_ids={v.get('DOI')for v in other if v.get('DOI')}
                if len(new_ids)>=max(a['total-results'],verify['total-results']):break
            p.issue('incomplete page');break
        params['cursor']=a['next-cursor']
    else:p.issue('page limit')
    if not cursor and term:p.completed.append(term)

def resume_searches(queries,previous,requested=''):
    """Retry missed cases before rechecking successes from the same rotation."""
    covered=set(previous.get('covered',()))
    attempted=set(previous.get('queries',())) if previous.get('status')!='ok' else set()
    remaining=[pair for pair in queries if pair[0] not in covered or pair[0]==requested]
    remaining.sort(key=lambda item:(item[0]!=requested,item[0] in attempted))
    return remaining

def sweep_checkpoint(probe,queries):
    """Arrival of a response, including zero results, completes one case query."""
    needed={term for term,_ in queries}
    received=needed.intersection(set(probe.completed)|set(probe.previous.get('covered',())))
    return sorted(received) if received!=needed else []

def cross_stream(probes,retros,deep,streams=('primary','earth','cr','rotate'),budget=270):
    stop=time.monotonic()+budget
    for key in streams:
        p=probes['venues' if key=='primary' else key]
        qs=[]
        if key=='cr':
            qs=[dict(term=q,filters='from-created-date:'+p.start(),depth=4)for q in
                ('earthquake','earthquakes','tsunami','coseismic','aftershock','backprojection','postseismic','rupture','地震','海啸')]
            if deep:
                qs.extend(dict(term=q,filters='from-update-date:'+p.start(2),depth=4)for q in ('earthquake','tsunami'))
                begin=(now()-timedelta(days=4)).date().isoformat()
                qs.append(dict(filters='from-index-date:'+begin+',update-type:retraction',depth=8,rows=800))
        if key in ('primary','venues'):
            # First fetch the small high-priority feed. Scan the remaining
            # journals after the urgent event queries with the same API budget.
            qs=regular_plan(p,deep) if key=='venues' else [
                q for q in journal_queries(p,deep) if q['label'].startswith('GRL ·')]
        if key=='earth':qs=[dict(filters='prefix:10.31223,from-created-date:'+p.start(7))]
        if key=='rotate':
            # Slow general index responses must not consume the entire
            # allowance for the event-specific queries. No parallel API traffic.
            # Eight medium responses can exceed 90 s when the API is busy.
            # Keep the same page count; the checkpoint preserves partial work.
            stop=max(stop,time.monotonic()+min(165,max(90,17*len(retros))))
            qs=[dict(term=q,filters='from-pub-date:'+y,depth=1,rows=120,cursor=False)for q,y in retros]
        for params in qs:
            if time.monotonic()>stop:
                p.issue('transfer budget');break
            try:
                if key=='primary':priority_pass(p,params)
                elif key=='venues':journal_pass(p,params)
                else:cross(p,**params)
            except RateLimited as exc:
                p.issue(exc);break
            except Exception as exc:
                p.issue(exc)
                if len(p.problems)>=2:break
        if 'HTTP 429'in p.problems:
            for x in ('cr','earth','rotate','venues'):
                if not probes[x].calls and not probes[x].problems:probes[x].issue('HTTP 429')
            break
def accept_oa(p,rows):
    for a in rows:p.notices.update(oa_alerts(a))
    p.accept([openalex(v)for v in rows],len(rows))

def issue_window(p,serials,start,end,*,types='',pages=10):
    """Read a bounded range completely. Never advance on holes or source drift."""
    where=('primary_location.source.id:'+'|'.join(serials)+types+
           ',from_publication_date:'+start+',to_publication_date:'+end)
    seen=set()
    target=None
    inventory={key:[] for key in serials}
    for page in range(1,pages+1):
        time.sleep(2)
        r=get(supplement.API,dict(filter=where,select=OA_FIELDS,sort='publication_date:desc',
              per_page=200,page=page),timeout=25,attempts=2)
        n=r['meta']['count']
        if type(n)!=int or n<0 or n!=target and target is not None:
            p.issue('changed page count');return
        target=n
        for a in r['results']:
            src=((a.get('primary_location') or {}).get('source') or {}).get('id','')
            if (src.split('/')[-1] not in serials or not start<=a.get('publication_date','')<=end
                or not a.get('id') or a['id'] in seen or (types and a.get('type')!='article')):
                p.issue('inconsistent issue page');return
            seen.add(a['id'])
            inventory[src.split('/')[-1]].append(a['publication_date'])
        if len(seen)>n:
            p.issue('excess issue rows');return
        accept_oa(p,r['results'])
        if len(seen)==target:return inventory
        if len(r['results'])!=200:
            p.issue('incomplete issue page');return
    p.issue('page limit')

def archive_window(offset,today):
    # Use fixed quarters instead of indexing a moving list that stops at row 9600.
    # Walk oldest first. Late registrations are also seen by current feed readers.
    quarters=(today.year-2000)*4+(today.month-1)//3+1
    year,q=divmod(offset%quarters,4)
    start=today.replace(year=2000+year,month=1+q*3,day=1)
    end=start.replace(year=start.year+int(q==3),month=1+(q+1)%4*3)-timedelta(days=1)
    return start.isoformat(),min(end,today).isoformat()

def domestic_issues(p,deep,offset):
    today=now().date()
    # Preserve the full look-back even when a last-success checkpoint is present.
    def check_window(label,venues,days):
        start=(today-timedelta(days=days)).isoformat()
        inventory=issue_window(p,venues,start,today.isoformat())
        if p.problems or inventory is None:return
        p.regional[label]=dict(checked=iso(now()),since=start,through=today.isoformat(),journals={
            key:dict(name=title,count=len(inventory[key]),latest=max(inventory[key],default=''))
            for key,title in venues.items() if key in CN_JOURNALS})
    check_window('recent',OA_REGIONAL,85)
    # Quarterly and delayed issues may be entirely outside the regular
    # window. This is an independent index, never a publisher success.
    older=p.previous.get('regional',{}).get('extended',{}).get('checked')
    if not p.problems and (not older or now()-asdate(older)>=timedelta(hours=24)):
        check_window('extended',{k:CN_JOURNALS[k] for k in ('S4306544030','S2764725926')},370)
    if deep and not p.problems:
        lo,hi=archive_window(offset,today)
        p.queries.append(lo+' – '+hi)
        issue_window(p,OA_REGIONAL,lo,hi)

def archive_month(month,today):
    """Use an absolute month checkpoint so January never moves an unfinished window."""
    last=today.replace(day=1)-timedelta(days=1)
    upper=last.year*12+last.month-1
    if type(month)!=int or not 2000*12<=month<=upper:month=upper
    y,m=divmod(month,12)
    start=today.replace(year=y,month=m+1,day=1)
    end=start.replace(year=y+int(m==11),month=(m+1)%12+1)-timedelta(days=1)
    return start.isoformat(),end.isoformat(),month-1

def core_issues(p,deep=False):
    # A title can omit both the word earthquake and the event name.
    today=now().date()
    issue_window(p,supplement.CORE_VENUES,p.start(15),today.isoformat(),types=',type:article')
    if deep and not p.problems:
        # Keep a distinct cursor from the Chinese journals' quarterly pass.
        # If an individual page is missing, next run retries the same month.
        lo,hi,nxt=archive_month(p.previous.get('nextMonth'),today)
        p.queries.append(lo+' – '+hi)
        p.next_month=nxt+1
        issue_window(p,supplement.CORE_VENUES,lo,hi,types=',type:article',pages=20)
        if not p.problems:p.next_month=nxt

def open_stream(p):
    # A compact, keyless fall-back search across titles and abstracts.
    for q in ['earthquake OR tsunami','coseismic OR aftershock OR postseismic']:
        params={'filter':f'title.search:{q},from_publication_date:{p.start(10)},to_publication_date:{now().date()}',
                'per_page':200,'select':OA_FIELDS,'sort':'publication_date:desc'}
        for page in range(1,6):
            a=get('https://api.openalex.org/works',{**params,'page':page},timeout=25,attempts=2)
            accept_oa(p,a['results'])
            if page*200>=a['meta']['count'] or len(a['results'])<200:break
            time.sleep(2)
        else:p.issue('page limit')
        time.sleep(1)
def thematic_issues(p):
    for rows in topic_feed.incremental(p):accept_oa(p,rows)
def oa_stream(tasks,deep,position,first='oa'):
    # One sequential queue for one shared service. A limit stops the entire
    # queue. Give the next search a turn first on the next independent run.
    streams={'oa':(open_stream,()),'core':(core_issues,(deep,)),'domestic':(domestic_issues,(deep,position)),
             'thematic':(thematic_issues,())}
    keys=list(streams)
    split=keys.index(first) if first in keys else 0
    order=keys[split:]+keys[:split]
    for i,k in enumerate(order):
        reader,args=streams[k]
        safely(reader,tasks[k],*args)
        if 'HTTP 429'in tasks[k].problems:
            for other in order[i+1:]:
                tasks[other].deferred=True
                tasks[other].issue('HTTP 429')
            return order[(i+1)%len(order)]
    return 'oa'

DC_BASE=('earthquake','earthquakes','tsunami','tsunamis','coseismic','postseismic','aftershock',
         'aftershocks','foreshock','foreshocks','rupture','megathrust','tsunamigenic','backprojection',
         'InSAR','NISAR','DInSAR','"finite fault"','"fault slip"','"co seismic"','"seismic waveforms"',
         '"seismic source"','"geodetic inversion"','"moment tensor"','"focal mechanism"','"kinematic slip"',
         '"source time function"','"finite fault inversion"','"strong motion"','"ground motion"','"source inversion"',
         '"surface rupture"','"fault displacement"','"rupture model"','"fault geometry"','"seismic waveform"',
         '"seismic sequence"','"geodetic displacement"','"seismogeodetic"','"slow slip"','"afterslip"','"afterslip model"',
         '"海底压力"','"海底压强"','"震后形变"','"地表破裂"','"断层滑动"','"矩张量"','"地震波形"','"地震"','"海啸"','"海嘯"','"余震"','"震源"','"同震"','"反投影"','"津波"')
def dc_expression():
    # DataCite tokenises unquoted CJK terms; require adjacent characters.
    return '('+' OR '.join('titles.title:'+t for t in DC_BASE)+')'
def dc_stream(p):
    # Limit the transfer to the four types supported by metadata.datacite.
    # Software, registrations and peer reviews cannot crowd out new preprints.
    expression=dc_expression()+' AND types.resourceTypeGeneral:(Dataset OR Preprint OR ConferencePaper OR Report)'
    fields='doi,titles,creators,publisher,publicationYear,types,descriptions,dates,relatedIdentifiers,container,created,state'
    import deposits
    start=p.start()+'T00:00:00Z';end=iso(now())
    params={'query':expression+' AND created:['+start+' TO '+end+']','page[size]':50,'fields[dois]':fields}
    stop=time.monotonic()+180
    seen=set()
    expected=None;cursor='1';used={cursor}
    for page in range(1,13):
        if time.monotonic()>stop:
            p.issue('transfer budget');break
        def request():
            return get(deposits.API,{**params,'page[cursor]':cursor},timeout=48,attempts=2)
        a,issue=deposits.paged_result(request,len(seen),expected,50,stop)
        if expected is None:expected=a['meta']['total']
        rows=[]
        for row in a['data']:
            ident=deposits.identity(row)
            created=row['attributes'].get('created')
            if ident in seen or not created or not start<=iso(asdate(created))<=end:
                p.issue('inconsistent deposit page');return
            seen.add(ident)
            rows.append(datacite(row))
        p.accept(rows,len(rows))
        if issue:p.issue(issue);return
        if len(seen)==expected:
            p.queries.append('created '+start[:10]+' – '+end[:10])
            return
        cursor=deposits.cursor_after(a,used)
        if not cursor:
            p.issue('missing deposit cursor');return
        time.sleep(2)
    else:p.issue('page limit')
def geoatom_stream(p):
    feed=get(SOURCES['geoatom'][1],text=True,timeout=20,attempts=2,size=4000000)
    head=xml.fromstring(feed)
    if not (head.findtext('{*}id') or '').endswith('/atom/physics.geo-ph'):
        raise ValueError('Unexpected arXiv subject feed')
    p.accept(list(arxiv(feed)),len(head.findall('{*}entry')))
def arxiv_stream(p):
    s='(ti:earthquake OR ti:tsunami OR ti:aftershock OR ti:coseismic OR ti:"seismic rupture" OR cat:physics.geo-ph) AND submittedDate:['+p.start(14).replace('-','')+'0000 TO '+now().strftime('%Y%m%d')+'2359]'
    a=get('https://export.arxiv.org/api/query',{'search_query':s,'max_results':180,'sortBy':'submittedDate','sortOrder':'descending'},text=True,timeout=33,attempts=2)
    p.accept(list(arxiv(a)))
    if p.total>=180:p.issue('page limit')

def cast_monitor(p,deep):
    # "current" can lag allvolumes by several issues. Check both as
    # independent sources, and rotate older tables on deep passes.
    key=p.key
    endpoint=ISSUES[key][1]
    found={}
    def check(body,issue=None):
        rows=cast_issue(soup(body),key,issue)
        additions=[]
        for item in rows:
            prior=found.get(item['id'])
            if prior:
                if (prior['title'],prior['url'])!=(item['title'],item['url']):
                    raise ValueError('Conflicting CAST issue assignments')
            else:additions.append(item)
        found.update({v['id']:v for v in additions})
        p.accept(additions)
    try:
        check(get(endpoint,text=True,timeout=23,attempts=2))
    except RateLimited:raise
    except Exception as exc:p.issue(exc)
    if not deep and key!='castdd' and found:return
    time.sleep(4)
    links=cast_archive(get(endpoint.rsplit('/',1)[0]+'/allvolumes',text=True,timeout=23,attempts=2),key)
    selected=links[:1]
    if deep and len(links)>1:
        selected+=list(p.batches(links[1:],1,lambda x:x[1]))
    for issue,href in selected:
        time.sleep(4)
        try:check(get(href,text=True,timeout=22,attempts=2),issue)
        except RateLimited:raise
        except Exception as exc:p.issue(exc)

def journal(p,known,index=None,deep=False):
    if p.key in CAST:
        return cast_monitor(p,deep)
    rows=toc(get(ISSUES[p.key][1],text=True,timeout=25,attempts=2),p.key)
    # Keep the full table available to the independent subject filter.
    # Detailed requests still target the event and waveform vocabulary.
    todo=[r for r in rows if FOCUS.search(r['title']+' '+r.get('_abstract','')[:640]) or serials.SIGNAL.search(scope_filter.norm(r['title']))]
    def relevant(row):
        title=row['title']
        previous=known.get(row['id'],{})
        if (previous and previous.get('abstractAvailable') and len(previous['date'])==10
                and previous.get('basis')!='seen' and previous.get('title')==title):return False
        return bool(previous or YEAR.search(title) or mags(title) or (index and (any(index.candidates(fold(title))) or
                  (row.get('_abstract') and row['date'] and index.assign(row)))))
    detail={'whu':whu_details,'zg':zg_details}.get(p.key,publisher_details)
    queue=[v for v in todo if v.get('url') and relevant(v)]
    if p.key in HEP:
        queue.sort(key=lambda r:(r['id'] in known,r['basis']!='seen',not index or not index.assign(r)))
    for r in p.batches(queue,5,lambda x:x['id']):
        try:
            time.sleep(4)
            h=r['url'].replace('/article/doi/','/cn/article/doi/')if p.key=='whu'else r['url']
            # An issue index can succeed while the publisher's abstract host
            # briefly stalls. Retry only the GET, never the parser or a 429.
            try:
                detail(r,get(h,text=True,timeout=18,attempts=2,size=3_500_000))
            except MissingWHUCitation:
                # The language-specific page sometimes returns a shell. Try
                # the journal's canonical DOI page once. A conflicting DOI,
                # a rate limit or an HTTP error never takes this path.
                if p.key!='whu' or h==r['url']:raise
                time.sleep(4)
                detail(r,get(r['url'],text=True,timeout=18,attempts=1,size=3_500_000))
        except Exception as e:
            p.issue(e)
            if not isinstance(e,ValueError) or len(p.problems)>1:break
    for r in todo:
        if not r['date'] or r['basis']=='seen':r.update(date=known.get(r['id'],{}).get('date') or now().date().isoformat(),basis=known.get(r['id'],{}).get('basis','seen'))
    if p.key in LOCAL_KEYS and not p.problems and any(r.get('journal')==ISSUES[p.key][0] for r in rows):
        try:
            time.sleep(4)
            en=get(ISSUES[p.key][1].replace('/CN/','/EN/'),text=True,timeout=20,attempts=1)
            issue_translation(rows,en,p.key)
        except Exception as e:p.issue(e)
    p.accept([v for v in rows if v.get('date')],len(rows))

def hep_stream(tasks,known,index,group=HEP,deep=False):
    """One sequential reader per shared publisher origin."""
    limited=False
    for n,key in enumerate(group):
        p=tasks[key]
        if limited:
            p.issue('HTTP 429');continue
        if n:time.sleep(4)
        safely(journal,p,known,index,deep)
        limited='HTTP 429'in p.problems

def reports(p,known):
    links=institutional_list(get(IEF,text=True,timeout=23,attempts=3))
    p.accept([],len(links))
    fresh=[(h,t) for h,t in links.items() if ('ief-'+h.split('/')[-1].split('.')[0]) not in known]
    for h,title in p.batches(fresh,18,lambda x:x[0]):
        try:
            time.sleep(3.1)
            r=institute(h,get(h,text=True,timeout=21,attempts=1))
            if r:p.rows.append(r)
        except Exception as e:
            p.issue(e)
            if len(p.problems)>1:break
def engineering(p,known):
    links=iem_records(get(IEM_HOME,text=True,timeout=16,attempts=2))
    p.accept([],len(links))
    fresh=[(k,h) for k,h in links.items() if k not in known]
    for key,href in p.batches(fresh,12,lambda x:x[0]):
        try:
            time.sleep(2.5)
            note=iem_note(href,get(href,text=True,timeout=16,attempts=1))
            if note:p.rows.append(note)
        except Exception as exc:
            p.issue(exc)
            if isinstance(exc,RateLimited) or len(p.problems)>1:break

def safely(fn,probe,*args):
    try:fn(probe,*args)
    except Exception as exc:probe.issue(exc)
    print(probe.key,probe.status()['status'],probe.total,flush=True)
def retrospective(events,index,offset,targets=None):
    """Bounded case sweep distinct from the date and source streams."""
    named=sorted((e for e in events if e.get('key')in index.c),key=lambda e:e['id'])
    jobs=[];turn=offset//3
    def add(e,clue=None):
        if not clue:
            manual=index.special.get(e['id'],{}).get('aliases',[])
            clues=manual or sorted((x for x in aliases(e) if x.isascii()),key=lambda x:(len(x.split()),-len(x),x))
            if not clues:return
            clue=clues[0]
        y=e['t'][:4]
        query=(clue+' '+y+' 地震' if re.search('[\u3400-\u9fff]',clue) else clue+' '+y+' earthquake')
        pair=(query,y+'-01-01')
        if pair not in jobs:jobs.append(pair)
        if targets is not None:targets.setdefault(query,set()).add(e['id'])
    # Cycle the priority list within twelve successful rounds, in addition to recent-event searches.
    priority=read(CONFIG/'watch.json',[])
    take=min(4,max(1,(len(priority)+11)//12))
    if priority:
        for n in range(take):
            key,name=priority[(turn*take+n)%len(priority)]
            if key in index.bykey:add(index.e[index.bykey[key]],name)
    if named:
        for n in range(3):add(named[(offset+n)%len(named)])
    auto=[];china=[];world=[]
    for e in sorted(events,key=lambda v:v['t'],reverse=True):
        if not e['cn'] and e['m']<6.5:continue
        if e['id']not in index.special:
            if not aliases(e):continue
            auto.append(e)
        if e['cn'] and e['m']>=4.5:china.append(e)
        if not e['cn']:world.append(e)
    for group in (china,world):
        if group:add(group[0])
    if auto:
        for n in (turn,turn+len(auto)//2,turn+1,turn+2,turn+3):
            if len(jobs)>=7+take:break
            add(auto[n%len(auto)])
    return jobs[:7+take]
def catch_up_events(events,tasks,prior,targets,at):
    """Check newly admitted events on this run, after all origin feeds have merged."""
    probe=tasks['rotate']
    history=prior.get('lookups',{}).copy()
    sweeps.stamp_success(history,targets,probe.completed,at)
    if any('HTTP 429'in tasks[k].problems for k in ('cr','earth','rotate','venues') if k in tasks) or any(reason!='transfer budget' for reason in probe.problems):
        return history
    if not tasks['cr'].calls and not probe.calls:return history
    choices,recent=sweeps.planned(events,Index(events),history,at)
    done=len(probe.completed)
    for term,start in choices:
        if term in probe.completed:
            sweeps.stamp_success(history,recent,[term],at)
            continue
        try:cross(probe,term,'from-pub-date:'+start,depth=1,rows=120,cursor=False)
        except Exception as exc:
            probe.issue(exc);break
    sweeps.stamp_success(history,recent,probe.completed[done:],at)
    print('Event searches',len(probe.completed),'including recent checks',len(probe.completed)-done,flush=True)
    return history

def version_candidates(works,subjects,incoming):
    """Use recent primary records and the subject index without treating them as event evidence."""
    pending={p['id']:p for p in incoming if p and p.get('kind')=='preprint' and p.get('related')
             and serials.candidate(p)}
    return {**subjects,**pending,**works}

def related_records(works,probe,cursor=''):
    """Hydrate explicit publication links in small batches, never arbitrary upstream URLs."""
    ids=sorted({v for p in works.values() if p['kind'] in ('article','preprint','conference')
                for v in p.get('related',[]) if v not in works and doi(v) and ',' not in v and ':' not in v
                and not v.startswith(('10.5281/','10.13140/','10.17632/','10.48550/'))})
    if not ids or 'HTTP 429' in probe.problems:return []
    # Keep this position independent of retrospective searches. Long
    # backfills can otherwise cause the first 12 identifiers to repeat.
    from bisect import bisect_right
    start=bisect_right(ids,cursor or '')%len(ids)
    batch=(ids[start:]+ids[:start])[:12]
    try:
        time.sleep(1.8)
        res=get(CR,{'rows':len(batch),'select':FIELDS,'filter':','.join('doi:'+d for d in batch)},timeout=25,attempts=2)['message']['items']
        probe.accept([],len(res))
        probe.version_after=batch[-1]
        return [p for row in res if doi(row.get('DOI')) in batch and (p:=crossref(row))]
    except Exception as exc:
        probe.issue(exc);return []

def screen_notices(works,probes,old,day,potential=()):
    """Only update matching holdings. Keep reasons without adding unrelated retraction data."""
    notices=old.get('withdrawn',{}).copy()
    for p in probes:
        for k,why in p.notices.items():
            if k in works or k in potential:notices.setdefault(k,{**why,'firstSeen':day})
    if len(set(notices)-set(old.get('withdrawn',{})))>25:
        raise RuntimeError('Unexpected volume of notices, requires source review')
    for k in notices:works.pop(k,None)
    for p in works.values():
        if p.get('inferred') in notices:p.pop('inferred',None)
    return notices

def open_metadata(p,rows,known,subjects,since=''):
    """One exact-DOI request. Carry neither old event links nor old tags into new evidence."""
    fresh={}
    archived={**subjects,**known}
    for row in rows:
        if row and serials.venue(row):
            key=row['id']
            fresh[key]=merge(row,fresh.get(key))
    candidates={}
    for key,item in fresh.items():
        if item.get('_abstract') or not openaire.supported(key):continue
        previous=archived.get(key,{})
        if previous.get('zh') and previous.get('title')==item['title']:continue
        title=scope_filter.norm(item['title'])
        if not previous and not any(test.search(title) for test in (
                serials.PHYSICAL,serials.GEODETIC,serials.CONTEXT)):continue
        if scope_filter.reason(item) in ('health','social','application'):continue
        candidates[key]=item
    for key in sorted(archived):
        item=archived[key]
        if (item.get('date','')>=since and not item.get('zh') and key not in fresh and openaire.supported(key) and
                serials.venue(item) and item.get('model')!='整理'):
            candidates[key]=item
    batch={item['id']:item for item in p.batches(list(candidates.values()),openaire.BATCH,
                                                  lambda item:item['id'],priority=4)}
    if not batch:
        p.deferred=True
        return
    texts=openaire.lookup(batch)
    # Same DOI and same normalized original title. Never publish the description.
    result=[]
    for k,ab in texts.items():
        r={name:batch[k][name]for name in ('id','kind','title','authors','authorCount','date','basis',
            'journal','url','revision','publisherTitle','translation')if name in batch[k]}
        r.update(sources=sorted(set(batch[k]['sources'])|{'OpenAIRE'}),_abstract=ab)
        result.append(r)
    p.accept(result)
    print('OpenAIRE · abstracts',len(result),'of',len(batch),flush=True)

def run_jobs(events,known,old,deep,track='',place='',citation='',archive=False):
    # Revisit one journal interval on the daily pass. Broad abstract recovery
    # is reserved for an explicit archive request.
    since='' if archive else (now().astimezone(BJ).date()-timedelta(days=29)).isoformat()
    previous_subjects=serials.load()
    journal_records={**previous_subjects,**known}
    urgent=priority_doi.parse(citation)
    if place and not track:raise ValueError('填写检索地名时请同时指定震例编号。')
    pool=Pool([*events,*jsonlines(discover.RESERVE)])
    ix=Index(events)
    tasks={k:Probe(k,old.get('checks',{}).get(k,{}),rotation=old.get('rotations',{}).get(k,[])) for k in SOURCES}
    observations={}
    if not deep:
        for k in ['waves','significant','gcmt','ngl','runups','comet','dart','pmel']:tasks.pop(k)
    targets={}
    retros=retrospective(events,ix,int(old.get('offset',0)),targets)
    watch=None
    if track:
        (query,track_since,n),watch=focus.prepare(pool,focus.select(pool,track),place)
        # Permit a historical or smaller case to enter the first pass immediately.
        retros=list(dict.fromkeys([(query,track_since),*retros]))
        targets.setdefault(query,set()).add(n)
        print('Requested event QA-%05d'%n,flush=True)
    planned=retros
    retros=resume_searches(planned,tasks['rotate'].previous,query if track else '')
    publisher=old.get('copernicus',{}).copy()
    def read_publisher(probe):
        publisher.update(copernicus.monitor(probe,publisher))
    direct=old.get('earthDirect',{}).copy()
    def direct_earth(probe):
        direct.update(earth_archive.monitor(probe,direct,deep))
    def datacite_feeds():
        import deposits
        safely(dc_stream,tasks['dc'])
        extra=tasks['repositories']
        if 'HTTP 429' in tasks['dc'].problems:
            extra.deferred=True
            return
        time.sleep(2)
        safely(deposits.monitor,extra,deep)
    def earthquakes_and_products():
        # One queue for the two ComCat pulls and matching product details.
        safely(seismic,tasks['usgs'])
        if 'HTTP 429'in tasks['usgs'].problems:
            tasks['finite'].deferred=True
            return
        time.sleep(1.8)
        safely(source_products.update_finite,tasks['finite'],observations,deep)
    def ngl_stream():
        # The holdings and earthquake products share a single public host.
        p=tasks[gnss_offsets.SOURCE]
        safely(gnss_offsets.refresh,p,observations,deep)
        if 'ngl' in tasks:
            if 'HTTP 429'in p.problems:tasks['ngl'].issue('HTTP 429')
            else:
                time.sleep(4)
                safely(observatories.update_stations,tasks['ngl'],observations)
    with cf.ThreadPoolExecutor(max_workers=8)as executor:
        oa_run=executor.submit(oa_stream,tasks,deep,int(old.get('domesticPosition',0)),old.get('openNext','oa'))
        futures=[executor.submit(cross_stream,tasks,retros,deep),oa_run]
        futures.append(executor.submit(hep_stream,tasks,journal_records,ix))
        futures.append(executor.submit(hep_stream,tasks,journal_records,ix,CAST,deep))
        futures.append(executor.submit(earthquakes_and_products))
        futures.append(executor.submit(datacite_feeds))
        if 'significant' in tasks:futures.append(executor.submit(noaa_stream,tasks,observations))
        for k,p in tasks.items():
            if k in HEP or k in CAST or k in ('usgs','finite','dc','repositories','significant','waves','runups','dart'):continue
            if k in geodata.SOURCES:
                futures.append(executor.submit(safely,geodata.refresh,p,observations,deep))
                continue
            if k=='coseis':
                futures.append(executor.submit(safely,coseis.update,p,observations))
                continue
            if k=='esm':
                futures.append(executor.submit(safely,strongmotion.update,p,observations,events,deep))
                continue
            if k=='nied':
                futures.append(executor.submit(safely,regional_models.load_japan,p,observations))
                continue
            if k=='nzslip':
                futures.append(executor.submit(safely,regional_models.load_nz,p,observations,deep))
                continue
            if k=='pmel':
                futures.append(executor.submit(safely,sea_level.update_pages,p,observations))
                continue
            if k=='comet':
                futures.append(executor.submit(safely,source_products.update_comet,p,observations))
                continue
            if k=='jggs':
                futures.append(executor.submit(safely,geodesy.monitor,p,deep,journal_records))
                continue
            if k=='dzyj':
                futures.append(executor.submit(safely,dzyj.monitor,p,deep,known))
                continue
            if k=='ngl':continue
            if k==gnss_offsets.SOURCE:
                futures.append(executor.submit(ngl_stream))
                continue
            if k=='geoscope':
                futures.append(executor.submit(safely,directories.fetch_geoscope,p,deep,pool))
                continue
            if k=='europe':
                futures.append(executor.submit(safely,europe_pmc.monitor,p,deep))
                continue
            if k in ('cr','rotate','earth','venues','oa','core','domestic','thematic','openaire','iscdoi','isccn'):continue
            task=(seismic if k in ('usgs','emsc','cenc')else
                  fieldnotes.monitor if k in fieldnotes.HOMES else
                  {'gfz':directories.fetch_gfz,'gcmt':directories.fetch_gcmt,'isc':directories.fetch_isc,
                   'nedc':bulletin_cn,'arxiv':arxiv_stream,'egujournals':read_publisher,'eadirect':direct_earth,'geoatom':geoatom_stream,'warehouse':usgs_works.monitor,'ief':reports,'iem':engineering,'pku':rapid.fetch}.get(k,journal))
            params=[journal_records,ix] if task==journal else [known] if task in (reports,engineering,rapid.fetch,fieldnotes.monitor) else []
            futures.append(executor.submit(safely,task,p,*params))
        for f in futures:f.result()
    for key in ('usgs','emsc','cenc'):
        pool.add(key,tasks[key].rows)
    pool.add('cenc',tasks['nedc'].rows)
    for key in ('significant','waves'):
        if key in tasks:pool.supplement(key,tasks[key].rows)
    updated=pool.finish(cases())
    product_catalogue=observations.get('coseis') or read(coseis.FILE,{})
    coseis.promote(updated,discover.candidates(pool),product_catalogue)
    lookups=catch_up_events(updated,tasks,old,targets,now())
    priority_records=priority_doi.request(urgent,tasks)
    # The three priority titles have already run. Never retry a limited
    # service in this run, even when earlier pages were successful.
    if any('HTTP 429' in tasks[k].problems for k in ('cr','earth','rotate','venues')):
        if not tasks['venues'].problems:tasks['venues'].issue('HTTP 429')
    else:
        cross_stream(tasks,[],deep,streams=('venues',),budget=195 if deep else 155)
    for src in ('gfz','gcmt','isc','geoscope'):
        if src in tasks:
            print('Matched',src,directories.attach(pool,src,tasks[src].rows),flush=True)
    refs=isc_links.references(updated,tasks['isc'].rows)
    pending=isc_links.queue(refs,old.get('iscQueue',{}),updated,{**known,**previous_subjects},old.get('withdrawn',{}))
    safely(isc_cn.lookup,tasks['isccn'],tasks['isc'].rows,pending)
    blocked=any('HTTP 429' in tasks[k].problems for k in ('cr','earth','rotate','venues'))
    try:
        _,extra_refs=isc_links.request(tasks['iscdoi'],pending,updated,CR,FIELDS,blocked)
        refs.update(extra_refs)
    except Exception as exc:tasks['iscdoi'].issue(exc)
    abstracts=[*priority_records,*(r for key in ('venues','cr','oa','rotate','core','thematic','iscdoi') for r in tasks[key].rows)]
    safely(open_metadata,tasks['openaire'],abstracts,known,previous_subjects,since)
    checks={**old.get('checks',{}),**{k:p.status()for k,p in tasks.items()}}
    covered=sweep_checkpoint(tasks['rotate'],planned)
    if covered:checks['rotate']['covered']=covered
    for k,p in tasks.items():
        print('Check',k,checks[k]['status'],p.total,flush=True)
    if not any(tasks[k].calls for k in ('cr','venues','dc','repositories','oa','europe','warehouse','arxiv','egujournals','eadirect','geoatom','hep','wee','castch','castpg','castdd','jggs','dzyj','nldz','whu','dd','dz','zg','ief','iem','igp','gec','pku','core','domestic','thematic','earth'))and not any(tasks[k].calls for k in ('cenc','nedc','usgs','emsc')):
        raise RuntimeError('All sources unavailable. Keep previous deployment.')
    rows=priority_records+[p for k,t in tasks.items() if k not in ('usgs','emsc','cenc','nedc','waves','significant','gfz','gcmt','isc','geoscope','ngl',gnss_offsets.SOURCE,'runups','comet','finite','dart','pmel') for p in t.rows]
    rows.extend(previous_subjects[k] for k in refs if k in previous_subjects)
    waiting=discover.candidates(pool)
    promoted=discover.promote(updated,waiting,rows,known)
    reserve=discover.persist(waiting)
    fresh=Index(updated)
    held={}
    works=pinned(collect(rows,fresh,known,held,references=refs),fresh)
    if deep and tasks['cr'].calls and not tasks['cr'].problems and not any('HTTP 429'in tasks[k].problems for k in ('rotate','venues')):
        more=related_records(version_candidates(works,previous_subjects,rows),tasks['cr'],old.get('versionAfter',''))
        if more:
            works=pinned(collect(more,fresh,works,held,references=refs),fresh)
            rows.extend(p for p in more if p)
        checks['cr']=tasks['cr'].status()
    # Fill missing abstracts by exact DOI. Keep the time and number of lookups bounded.
    previous_leads=list(jsonlines(leads.PATH)) if leads.PATH.is_file()else []
    lead_checks={}
    if tasks['oa'].calls and not tasks['oa'].problems and not any('HTTP 429'in tasks[k].problems for k in ('oa','core','domestic','thematic')):
        revisits=leads.due(previous_leads,works)
        # EPSL often registers only a title. Revisit it independently by DOI
        # along with new cases. Later abstracts can supply a specific event.
        preview=serials.refresh(previous_subjects,rows,works,old.get('withdrawn',{}),iso(now()))
        batch,checkpoint=supplement.plan({**preview,**works},{**previous_subjects,**known},old,revisits,since=since)
        if batch:
            try:
                additional=supplement.lookup(batch)
                tasks['oa'].accept([],len(additional))
                lead_checks={k:iso(now()) for k in revisits if k in batch}
                print('Unconfirmed DOIs rechecked',len(lead_checks),flush=True)
                for a in additional:tasks['oa'].notices.update(oa_alerts(a))
                metadata=[openalex(v)for v in additional]
                if any(metadata):
                    works=pinned(collect(metadata,fresh,works,held,references=refs),fresh)
                    rows.extend(p for p in metadata if p)
                old.update(checkpoint)
            except Exception as exc:tasks['oa'].issue(exc)
            checks['oa']=tasks['oa'].status()
    lead_ids={r['id'] for r in previous_leads}|set(fresh.leads)
    potential=lead_ids|set(previous_subjects)|{p['id'] for p in rows if p and serials.tracked(p)}
    withdrawn=screen_notices(works,tasks.values(),old,now().astimezone(BJ).date().isoformat(),potential)
    from intake import reconcile_versions
    reconcile_versions(works,held)
    # A revised title can change the subject without any formal withdrawal.
    # Fail closed on a bulk classification change or missing original evidence.
    held={k:r for k,r in held.items() if k in known and k not in works and k not in withdrawn}
    if len(held)>12:raise RuntimeError('Large subject change, review the affected editions')
    if held:
        print('Recheck changed subjects',dict(Counter(held.values())),flush=True)
        for p in works.values():
            if p.get('inferred') in held:p.pop('inferred',None)
            if 'related' in p:
                p['related']=[k for k in p['related'] if k not in held]
                if not p['related']:p.pop('related')
    for e in updated:
        if e.get('discovered') in held:
            e.pop('discovered')
        if e.get('discovered') in withdrawn:
            e['retiredWitness']=e.pop('discovered')
    # Never publish an empty page caused by a rejected publication witness.
    for i,ids in promoted.items():
        key=next((k for k in ids if k in works and i in works[k]['events']),None)
        if key:
            fresh.e[i].pop('retiredWitness',None)
            fresh.e[i]['discovered']=key
        else:
            event=fresh.e[i]
            updated.remove(event)
            reserve.append({'solutions':event['solutions']})
    stamp=iso(now())
    serials.transfer(previous_subjects,works)
    subjects=serials.refresh(previous_subjects,rows,works,withdrawn,stamp)
    serials.recover_editions(previous_subjects,works,subjects,withdrawn)
    if len(set(previous_subjects)-set(subjects)-set(works)-set(withdrawn))>12:
        raise RuntimeError('Large journal subject change, check titles first')
    priority_doi.report(urgent,priority_records,{**previous_subjects,**known},{**subjects,**works},withdrawn)
    added=sorted(set(works)-set(known)-set(previous_subjects))
    for k in previous_subjects.keys()&works.keys():
        for field in ('added','indexedAt'):
            if field in previous_subjects[k]:works[k][field]=previous_subjects[k][field]
    day=asdate(stamp).astimezone(BJ).date().isoformat()
    for k in added:works[k].update(added=day,indexedAt=stamp)
    for k in known.keys() & works.keys():
        if works[k].get('revision',0)>known[k].get('revision',1):
            works[k]['revisedAt']=stamp
    old_ids={e['id']for e in events}
    for event in updated:
        if event['id']not in old_ids:event['indexedAt']=stamp
    finished=set(tasks['rotate'].completed)|set(tasks['rotate'].previous.get('covered',()))
    advance=3 if planned and all(term in finished for term,_ in planned) else 0
    state=dict(at=stamp,checks=checks,offset=int(old.get('offset',0))+advance,
        added=len(added),addedEvents=len(updated)-len(events),deep=stamp if deep else old.get('deep'),ai=old.get('ai',{}))
    state.update(backfill=old.get('backfill',0),pending=old.get('pending',{}),cooldown=old.get('cooldown',{}))
    if old.get('readingAfter'):state['readingAfter']=old['readingAfter']
    if after:=tasks['cr'].version_after or old.get('versionAfter'):state['versionAfter']=after
    state['openNext']=oa_run.result()
    state['domesticPosition']=old.get('domesticPosition',0)+int(deep and checks['domestic']['status']=='ok')
    state['withdrawn']=withdrawn
    state['_held']=held
    state['_subjects']=subjects
    state['_newSubjects']=sorted(set(subjects)-set(previous_subjects))
    state['addedSubjects']=len(state['_newSubjects'])
    state['added']+=state['addedSubjects']
    print('Journal subjects',len(subjects),'new',state['addedSubjects'],flush=True)
    if held:state['subjectReview']=dict(Counter(held.values()))
    for field in ('pending','cooldown'):
        state[field]={k:v for k,v in state.get(field,{}).items() if k in works or k in subjects}
    if watch is not None:state['_watch']=watch
    state['_leads']=list(leads.available(fresh.leads,works,updated,withdrawn,previous_leads,lead_checks))
    state['leadReview']=dict(pending=len(state['_leads']),queried=len(lead_checks),included=len(lead_ids.intersection(added)))
    state['earthDirect']=direct
    state['copernicus']=publisher
    state['iscQueue']={k:v for k,v in pending.items() if k not in works and k not in subjects and k not in withdrawn}
    state['candidateEvents']=len(reserve)
    state['lookups']=lookups
    state['rotations']={k:p.rotation for k,p in tasks.items() if p.rotation}
    cloud_plan.record(state,old,os.environ)
    state['_observations']=observations
    return updated,works,added,state,reserve

def update(args):
    old=read(DATA/'status.json',{})
    events=list(jsonlines(DATA/'events.jsonl'));known=files()
    if len(events)<100 or len(known)<100:raise ValueError('Seed a checked historical snapshot before incremental updates')
    # Daily agency archives remain on GitHub. Server readings have a separate job.
    deep=(args.deep or not old.get('deep') or now()-asdate(old['deep'])>=timedelta(hours=22)) and not getattr(args,'origin',False)
    updated,works,added,state,reserve=run_jobs(events,known,old,deep,args.track.strip(),args.place.strip(),args.doi,archive=args.deep)
    if getattr(args,'origin',False):state['originCheck']=state['at']
    watch=state.pop('_watch',None)
    pointers=state.pop('_leads',[])
    held=state.pop('_held',{})
    subjects=state.pop('_subjects')
    extra=state.pop('_newSubjects')
    observations=state.pop('_observations',{})
    if len(updated)<len(events) or (set(known)-set(works))-set(held)-set(state['withdrawn'])-set(read(CONFIG/'exclude.json',{}))-set(read(CONFIG/'mirrors.json',{})):
        raise RuntimeError('Unexpected deletion')
    if len(added)+len(extra)>2000 or len(updated)-len(events)>350:raise RuntimeError('Unusually large change; check matching logic')
    print('New IDs',len(added),'new events',len(updated)-len(events),flush=True)
    if getattr(args,'origin',False) and not args.dry:
        # This private, short-lived file never goes to git. The optional
        # model runs separately and only after the publishing decision.
        try:
            from deepseek_notes import keep_sources
            keep_sources({**subjects,**works},set(added+extra))
        except Exception as exc:
            print('Reading sources unavailable',type(exc).__name__,flush=True)
    if args.stage_notes and not args.dry:
        from apply_notes import stage
        stage({**subjects,**works},added+extra,state,args.stage_notes,recent_only=not args.deep)
    elif args.ai:
        from cloud_notes import enrich
        try:state['ai']=enrich({**subjects,**works},added+extra,updated,args.ai)
        except Exception as e:
            print('Summary step skipped:',type(e).__name__)
            state['ai']=dict(at=iso(now()),state='skipped',completed=0)
    if not args.dry:
        if watch is not None:focus.commit(watch)
        save(DATA/'events.jsonl',updated)
        save(discover.RESERVE,reserve)
        save(leads.PATH,pointers)
        commit_works(works)
        serials.commit(subjects)
        observatories.commit(observations)
        sea_level.commit(observations)
        source_products.commit(observations)
        write(DATA/'status.json',json.dumps(state,ensure_ascii=False,indent=2))
    else:
        write(CACHE/'preview.json',state)
        save(CACHE/'preview-additions.jsonl',[public(works[k])for k in added]+[public(subjects[k])for k in extra])
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--track',default='',help='QA number, catalogue ID or USGS event URL')
    parser.add_argument('--doi',default='',help='Optional single DOI to look up without forcing a match')
    parser.add_argument('--place',default='',help='Optional single place name for a targeted search')
    parser.add_argument('--deep',action='store_true')
    parser.add_argument('--origin',action='store_true',help='Incremental server pass, leave the daily archive to Actions')
    parser.add_argument('--dry',action='store_true')
    parser.add_argument('--stage-notes',type=int,default=0)
    parser.add_argument('--ai',type=int,default=0)
    update(parser.parse_args())
