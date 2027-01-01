"""Fail closed before publishing if any event, reference, feed or generated link is broken."""
from build import OUT, SITE, title_parts, publication_days
from library import *
from xml.etree.ElementTree import parse as xmlparse
from urllib.parse import urlsplit,parse_qs
import collections
import serials
import catalogue_audit, deposits, warehouse_archive, publisher_issues
import dzyj
import audit_serials
import observatories,source_products
import directories

def check():
    events=list(jsonlines(DATA/'events.jsonl'))
    indicators=read(OUT/'metrics'/'journals.json')
    assert len(indicators['catalogue'])==20 and indicators['catalogue']==read(OUT/'meta.json')['journalKey']
    assert indicators['journals'].get('geophysical research letters',{}).get('issn')
    keys={e['id']:e for e in events}
    assert len(keys)==len(events) and len(keys)>=3400
    seen=set()
    for e in events:
        assert 0<e['id'] and e['src'] in e['solutions'] and -90<=e['lat']<=90 and -180<=e['lon']<=180
        for agency in ('gfz','gcmt','isc','geoscope'):
            if agency not in e:continue
            v=e[agency]
            if 'files' in v:
                assert agency=='geoscope' and directories.geoscope_files.valid(v,v['files']),(e['id'],agency)
            assert set(v)<=set('id t lat lon m z type mt center shift files'.split()) and directories.valid(agency,v),(e['id'],agency)
            assert any(directories.same(old,v) for old in e['solutions'].values()),(e['id'],agency)
            assert (agency,v['id']) not in seen
            seen.add((agency,v['id']))
        for k,s in e['solutions'].items():
            marker=(k,s['id'])
            assert marker not in seen,marker
            seen.add(marker)
    for pending in jsonlines(DATA/'reserve.jsonl'):
        assert set(pending)=={'solutions'} and pending['solutions']
        for src,v in pending['solutions'].items():
            assert src in ('usgs','emsc','cenc') and (src,v['id']) not in seen
            assert -90<=v['lat']<=90 and -180<=v['lon']<=180
            assert set(v)<=set('id t lat lon z m type place sig cn products'.split())
            seen.add((src,v['id']))
    for item in cases():
        assert any(item['id']==k[1]for k in seen),item['id']
    count=0;langs=0
    import scope_filter
    works=files()
    reviewed=read(CONFIG/'titles.json',{})
    subjects=serials.load()
    import reading_guard
    # Build and validation audit the same stored fields independently. Keep
    # checking source metadata, including rows whose translation was hidden.
    quality=reading_guard.audit_snapshot((works,subjects),reviewed)
    assert set(subjects).isdisjoint(works)
    from metadata import RETIRED_OPENALEX
    assert RETIRED_OPENALEX.isdisjoint(works) and RETIRED_OPENALEX.isdisjoint(subjects)
    assert set(read(CONFIG/'subject-only.json',{})).isdisjoint(works)
    assert set(subjects).isdisjoint(read(DATA/'status.json',{}).get('withdrawn',{}))
    assert set(subjects).isdisjoint(read(CONFIG/'exclude.json',{}))
    if subjects:
        assert len(subjects)==sum(1 for _ in jsonlines(serials.FILE))
        assert all(len(g)==1 or not any(v['id']in subjects for v in g) or
                   all(v['kind']=='data' and v['id']in subjects for v in g) or
                   any(v['kind']=='preprint' for v in g) and all(v['kind'] in ('preprint','article') and v['id'] in subjects for v in g)
                   for g in Families({**works,**subjects}).groups())
    for k,p in subjects.items():
        assert p==public(p) and p['events']==[] and p['proof']==[],k
        assert serials.qualifies(p) and p['kind'] in ('article','data','preprint','report') and legal_url(href(p)),k
        assert valid_date(p['added']) and valid_date(p['date']) and p['tags'] and set(p['tags'])<=set(RULES),k
        if p.get('indexedAt'):assert asdate(p['indexedAt']).astimezone(BJ).date().isoformat()==p['added'],k
        assert bool(p.get('en'))==bool(p.get('zh')),k
        if p.get('model','').startswith(('Qwen', 'DeepSeek')):
            from notes import consistent_subject,translated_title
            assert consistent_subject(p['title'],p.get('zh','')+' '+p.get('en','')),k
            if p.get('translation') and not p.get('publisherTitle'):
                if approved_title(p,reviewed.get(k)):assert p['translation']==reviewed[k]['translation'],k
                else:assert translated_title(p['translation'],p['title']),k
    scope_filter.verify(works.values())
    for family in Families(works).groups():
        actual=set(direct_events(family))
        for p in family:
            if '版本关联' in p['proof']:
                assert actual and set(p['events'])<=actual,p['id']
    assert set(works).isdisjoint(read(DATA/'status.json',{}).get('withdrawn',{}))
    assert set(works).isdisjoint(read(CONFIG/'exclude.json',{}))
    unconfirmed=leads.by_event(works,events,read(DATA/'status.json',{}).get('withdrawn',{}))
    if leads.PATH.is_file():
        for candidate in jsonlines(leads.PATH):
            assert scope_filter.reason(candidate) in ('','unconfirmed'),candidate['id']
            assert set(candidate)-{'checkedAt'}==set(leads.FIELDS)|{'events'}
            if 'checkedAt'in candidate:assert asdate(candidate['checkedAt'])
            assert (candidate['kind']in('article','preprint') or leads.instrument_data(candidate)) and candidate['id']not in works
            assert doi(candidate['id'])==candidate['id'] and set(candidate['events']).issubset(keys)
    for e in events:
        if e.get('discovered'):
            p=works[e['discovered']]
            assert e['id'] in p['events'] and p['kind'] in ('article','preprint'),e['id']
    for fn in sorted((DATA/'works').glob('*.jsonl')):
        for p in jsonlines(fn):
            count+=1
            assert p==public(p) and fn.stem==hashlib.sha256(p['id'].encode()).hexdigest()[:1]
            p=works[p['id']]
            assert p['events'] and len(p['events'])==len(p['proof'])
            assert all(i in keys for i in p['events']),p['id']
            assert p['tags'] and set(p['tags'])<=set(RULES.keys())
            assert bool(p.get('en'))==bool(p.get('zh')),p['id']
            if p.get('model','').startswith(('Qwen', 'DeepSeek')):
                from notes import consistent_subject,translated_title
                assert consistent_subject(p['title'],p.get('zh','')+' '+p.get('en','')),p['id']
                if p.get('translation')and not p.get('publisherTitle'):
                    entry=reviewed.get(p['id'])
                    if approved_title(p,entry):assert p['translation']==entry['translation'],p['id']
                    else:assert translated_title(p['translation'],p['title']),p['id']
            assert p['title'] and (p['journal'] or p['kind']!='article') and valid_date(p['date']) and valid_date(p['added']),p['id']
            if p.get('indexedAt'):
                assert asdate(p['indexedAt']).astimezone(BJ).date().isoformat()==p['added'],p['id']
            assert legal_url(href(p)) and ('url' in p or doi(p['id'])),p['id']
            if p.get('mirror'):assert legal_url(p['mirror'])
            if p.get('url'):
                assert legal_url(p['url'])
            langs+=int(bool(p.get('en')))
    assert count==len(works)
    index=read(OUT/'catalog.json')
    meta=index['meta']; entries=index['events']
    counts=meta.get('readingQuality',{})
    assert all(counts.get(k)==v for k,v in quality.items())
    assert type(counts.get('chineseOnly')) is int and counts['chineseOnly']>=0
    history=read(DATA/'history-check.json')
    assert meta.get('historyCheck')==history
    if history:
        assert history['fromYear']==2000 and history['toYear']==2009
        assert set(history['usgsM65'])=={str(y) for y in range(2000,2010)}
        historic=[e for e in events if e['t']<'2010']
        assert len(historic)>=history['events']>=history['large']>=sum(history['usgsM65'].values())
        total=collections.Counter(s['t'][:4] for e in events if (s:=e['solutions'].get('usgs')) and s['m']>=6.5)
        for year,n in {**history['usgsM65'],**history['controlM65']}.items():
            assert total[year]>=n,('USGS coverage changed',year,n,total[year])
        for ev in historic:
            if ev.get('indexedAt')==history['at'] and max(s['m']for s in ev['solutions'].values())<6.5:
                assert ev.get('discovered') or ev.get('retiredWitness'),('Missing historical source',ev['id'])
    origin=read(DATA/'origin.json',{})
    assert meta.get('origin',[])==origin.get('changes',[])[:8]
    assert meta.get('probes')==origin.get('probes',{})
    assert set(meta['probes'])<={'usgs','cenc','journals','datacite','eartharxiv'}
    assert all(iso(asdate(v))==v for v in meta['probes'].values())
    for change in meta.get('origin',()):
        assert set(change)=={'path','at','events','entries','sources'} and asdate(change['at'])
        assert change['path']in ('events','literature') and min(change['events'],change['entries'])>=0
        assert all(re.fullmatch('[a-zA-Z0-9_-]{1,30}',item)for item in change['sources'])
    assert meta['catalogues']['samples']==sum('samples' in e.get('geoscope',{}).get('files',{}) for e in events)
    assert read(OUT/'release.json')=={k:meta[k] for k in ('version','revision','at')}
    for x in range(24):
        for y in range(12):
            tile=OUT/'terrain'/f'{x}-{y}.webp'
            assert tile.stat().st_size>100 and tile.read_bytes()[:4]==b'RIFF'
    import ruptures
    if {ruptures.ARTICLE,ruptures.DATASET}<=works.keys():
        arrays={x['i'] for x in entries if x.get('imaging')}
        assert len(arrays)==56 and arrays==set(works[ruptures.ARTICLE]['events'])==set(works[ruptures.DATASET]['events'])
        curves=[read(OUT/'e'/str(i)/'info.json')['imaging'] for i in arrays]
        ruptures.validate(curves)
        assert sum(len(x['points'])for x in curves)==3190
    assert {e['i']for e in entries}==set(keys)
    observatories.validate(events,meta['observations'],OUT)
    import geonet,myanmar
    def compare_collection(path,body):
        assert (OUT/path).read_bytes()==body.encode(),path
    assert geonet.generate(works,compare_collection)==meta.get('geonet',{})
    assert myanmar.generate({**works,**subjects},compare_collection)==meta.get('gcap',{})
    source_products.validate(events,meta['products'],OUT)
    assert meta['warehouseAudit']==warehouse_archive.summary(read(warehouse_archive.REPORT))
    assert meta['depositAudit']==deposits.summary(read(deposits.REPORT))
    assert meta['journalAudit']==audit_serials.summary(read(audit_serials.REPORT))
    assert meta['events']==len(keys) and meta['identifiers']==len(works)+len(subjects)
    assert meta['subjects']==sum(1 for g in Families(subjects).groups()) and meta['linked']+meta['subjects']==meta['records']
    manifest=read(OUT/'manifest.json')
    lookup=read(OUT/'bookmarks.json')
    assert len(manifest)==32 and lookup['parts']==manifest
    search=[];indexed={}
    assert lookup['revision']==meta['revision']
    for i,part in enumerate(manifest):
        indexed[i]=read(OUT/part)
        for p in indexed[i]:
            assert hashlib.sha256(p['id'].encode()).digest()[2]%32==i
            assert all(lookup['versions'].get(v)==i for v in p.get('versions',[]))
            search.append(p)
    assert sum(bool(p.get('zh')) for p in search)==meta['notes']+counts['chineseOnly']
    coverage=catalogue_audit.compact(read(catalogue_audit.REPORT),search)
    coverage['publisherIssues']=publisher_issues.compact(read(publisher_issues.PATH))
    coverage['dzyj']=dzyj.inventory(read(CONFIG/'dzyj-issues.json'))
    audit=meta['catalogueAudit']
    assert audit['path']=='coverage-'+hashlib.sha256(pack(coverage).encode()).hexdigest()[:15]+'.json'
    assert audit['titles']==len(coverage['rows']) and read(OUT/audit['path'])==coverage
    watched=set(coverage['monitored'])
    assert len(watched)==len(coverage['monitored']) and watched<={r[1][0] for r in coverage['rows']}
    live={code for r in coverage['rows'] if r[1][0] in watched for code in r[1]}
    assert all(set(ids)<=live for _,ids in serials.VENUES.values())
    recent=read(OUT/'recent.json')
    assert all(p['events'] and p['kind'] in ('article','preprint') and
               p['basis'] not in ('registered','seen') for p in recent)
    assert [p['date'] for p in recent]==sorted((p['date'] for p in recent),reverse=True)
    expected_titles=title_parts(indexed)
    assert expected_titles.keys()==lookup['titles'].keys()
    for key,part in expected_titles.items():
        path=lookup['titles'][key]
        assert path=='by-title/'+hashlib.sha256(pack(part).encode()).hexdigest()[:15]+'.json'
        assert read(OUT/path)==part
    assert len(search)==meta['records']==sum(meta['counts'].values())
    by=collections.defaultdict(set);identifiers=set()
    for p in search:
        for i in p['events']:
            by[i].add(p['id'])
        for ident in [p['id']]+p.get('versions',[]):
            assert ident not in identifiers
            identifiers.add(ident)
    assert identifiers==(set(works)|set(subjects))
    assert {k for p in search if not p['events'] for k in [p['id']]+p.get('versions',[])}==set(subjects)
    for p in search:
        if not p['events'] and p.get('versions'):
            assert p['kind'] in ('data','article','preprint') and [v['id'] for v in p['versionDetails']]==p['versions']
    for code,(journal,_) in serials.VENUES.items():
        items=[p for p in search if serials.venue(p)==code]
        assert meta['priority'][code]==dict(papers=len(items),linked=sum(bool(p['events']) for p in items),journal=journal)
        assert (OUT/'journals'/(code+'.xml')).is_file()
    from build import dated_science,sort_key
    through=read(OUT/'weekly/dates.json')['through']
    pair=read(OUT/'comparison.json')
    assert pair['revision']==meta['revision']
    shared=collections.Counter()
    for x in entries:
        folder=OUT/'e'/str(x['i'])
        assert (folder/'index.html').is_file() and (folder/'feed.xml').is_file() and (folder/'papers.xml').is_file()
        info=read(folder/'info.json')
        assert info['display']==x
        assert info.get('leads',[])==unconfirmed.get(x['i'],[])
        rows=read(folder/'papers.json',[])
        assert x.get('pubDays',[])==publication_days(rows),x['i']
        research=[p for p in rows if p['kind'] in ('article','preprint')]
        assert pair['topics'].get(str(x['i']),{})==collections.Counter(k for p in research for k in p['tags']),x['i']
        shared.update(f"{x['i']}-{j}" for p in research for j in p['events'] if x['i']<j)
        xml=xmlparse(folder/'recent.xml')
        ordered=sorted(dated_science(rows,through),key=sort_key,reverse=True)[:50]
        expected_links=['quakeatlas:'+p['id'] for p in ordered]
        assert [item.findtext('guid')for item in xml.findall('./channel/item')]==expected_links,x['i']
        assert len(rows)==x['n']==sum(x['k'].values()) and by[x['i']]=={p['id']for p in rows}
        for p in rows:
            assert x['i'] in p['events']
    assert shared==pair['shared']
    for old,target in meta['redirects'].items():
        for name in ('feed.xml','papers.xml','recent.xml'):
            assert (OUT/'e'/old/name).read_bytes()==(OUT/'e'/str(target)/name).read_bytes()
    feed_count=0
    for f in OUT.rglob('*.xml'):
        root=xmlparse(f).getroot()
        if f.name=='sitemap.xml':continue
        assert root.tag=='rss'
        feed_count+=1
        ids=set()
        for item in root.findall('./channel/item'):
            if f.name in ('papers.xml','recent.xml'):assert item.findtext('title','').startswith(('【期刊论文】','【预印本】'))
            if f.name=='conferences.xml':assert item.findtext('title','').startswith('【会议资料】')
            gu=item.findtext('guid')
            assert gu and gu not in ids
            ids.add(gu)
            link=item.findtext('link')
            if f.name in ('all-preprints.xml','reports.xml'):
                key=parse_qs(urlsplit(link).query)['paper'][0]
                typ='preprint' if f.name=='all-preprints.xml' else 'report'
                assert (subjects.get(key) or works[key])['kind']==typ
                if key in subjects:
                    assert link.startswith(SITE+'?tab=library&kind='+typ+'&paper=')
                    continue
            if f.parent==OUT/'journals':
                key=parse_qs(urlsplit(link).query)['paper'][0]
                assert gu=='quakeatlas:'+key and serials.venue(subjects.get(key) or works[key])==f.stem
                if key in subjects:
                    assert link.startswith(SITE+'?tab=library&q='+f.stem.upper()+'&paper=')
                    continue
            assert link.startswith(SITE+'e/'),link
            path=urlsplit(link[len(SITE):]);i=int(path.path.split('/')[1])
            assert i in keys
            if f.parent.parent==OUT/'e':
                assert i==int(meta['redirects'].get(f.parent.name,f.parent.name)),f
            if 'paper='in path.query:assert parse_qs(path.query)['paper'][0] in by[i]
    dates=read(OUT/'weekly/dates.json')
    expected={p['id'] for p in search if p['events'] and p['kind'] in ('article','preprint') and p['basis'] not in ('seen','registered')
              and len(p['date'])==10 and p['date']<=dates['through']}
    found=set()
    for month in dates['months']:
        assert re.fullmatch(r'20\d\d-\d\d',month)
        for p in read(OUT/'weekly/months'/(month+'.json')):
            assert p['id']not in found and p['date'].startswith(month)
            assert p['events'] and all(p['id'] in by[i] for i in p['events'])
            found.add(p['id'])
    assert expected==found
    assert 'data-root="../"' in (OUT/'weekly/index.html').read_text()
    preview=read(OUT/'library-preview.json')
    assert preview['revision']==meta['revision']
    assert dict(preview['titles'])==collections.Counter(p['journal']for p in search if p['kind']=='article')
    bins=preview['bins']
    assert len(bins['slots'])==len(preview['titles'])
    expected_slots={name:slot for (name,_),slot in zip(preview['titles'],bins['slots'])}
    expected_articles={p['id']:p for p in search if p['kind']=='article'}
    for slot,path in bins['paths'].items():
        assert re.fullmatch(r'by-journal/[0-9a-f]{15}\.json',path)
        rows=read(OUT/path)
        assert rows
        for p in rows:
            assert expected_slots[p['journal']]==int(slot)
            assert expected_articles.pop(p['id'])==p
    assert not expected_articles, 'journal lookup is incomplete'
    indexed={p['id']:p for p in search}
    assert all(indexed[p['id']]==p for p in preview['rows'])
    for path in ['weekly/index.html','index.html','style.css','app.js','globe.js','atlas-map.js','comparison.js','terrain/pb2002.gmt','discovery.js','search.js','journals.js',
                 'metrics/journals.json','metrics/LICENSE.txt','manrope-latin.woff2','manrope-OFL.txt','observations.js','records.js','imaging.js','mark.svg','relief.webp','relief-preview.webp','share.png','feed.xml','events.xml','preprints.xml','all-preprints.xml','reports.xml','journals.xml','conferences.xml','recent.xml','sources.xml','additions.json']:
        assert (OUT/path).stat().st_size>30
    totalsize=sum(f.stat().st_size for f in OUT.rglob('*')if f.is_file())
    assert totalsize<900_000_000
    print('Verified',len(keys),'events,',len(search),'unique works,',meta['notes'],'bilingual notes,',feed_count,'RSS feeds,',round(totalsize/1e6,1),'MB.')
    print('Last check',meta.get('at'))
    for k,info in meta['sources'].items():
        if info.get('status')!='ok':print('-',k,info.get('status','pending'),', '.join(info.get('errors',[])))
if __name__=='__main__':check()
