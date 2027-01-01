"""Generate a static library: time-stable, linkable earthquake pages and RSS feeds."""
from __future__ import annotations
from library import *
from catalogue import REGIONS,magnitude
from associate import pinyin
from update import SOURCES
import serials
import audit_serials
import reading_guard
import catalogue_audit, deposits, warehouse_archive, publisher_issues
import dzyj
import observatories,source_products,geonet,myanmar
from journal_metrics import display_journal
from sweeps import label_list
from email.utils import format_datetime
from itertools import combinations
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape
import html, shutil, unicodedata
OUT=ROOT/'public'
SITE=os.getenv('SITE_URL','https://fueryang0624.github.io/QuakeAtlas/').rstrip('/')+'/'
REG=read(CONFIG/'regions.json')
COUNTRIES=dict(zip('Afghanistan|Albania|Algeria|Anatahan Region, N. Mariana Islands|Australia|Austria|Azerbaijan|Balkans Nw|Brazil|California|Canada|China|Colombia|Colorado|Congo|Costa Rica|Ecuador|El Salvador|El Salvador-Guatemala|Ethiopia|France|Germany|Greece|Haiti|Honduras|India|Indonesia|Iran|Italy|Japan|Mexico|Myanmar (Burma)|Nepal|New Zealand|Nicaragua|North Carolina|Oklahoma|Pakistan|Peru|Philippines|Poland|Puerto Rico|Russia|Rwanda|South Africa|South Korea|Spain|Syria; Lebanon|Tajikistan|Tanzania|Texas|The Netherlands|Turkey|Venezuela|Taiwan|Türkiye|Chile|Papua New Guinea|Fiji|Maldives|United States|Bolivia|Dominican Republic|Guatemala|Vanuatu|Thailand|Alaska|Tonga|Taiwan region|Argentina|North Korea|South Sandwich Islands|Solomon Islands|Uzbekistan|Kyrgyzstan|Myanmar|Malaysia|Norway|Saudi Arabia|United Kingdom|Mongolia|Iceland|Palau|Georgia|Argentina'.split('|'),'阿富汗|阿尔巴尼亚|阿尔及利亚|北马里亚纳群岛|澳大利亚|奥地利|阿塞拜疆|巴尔干半岛西北部|巴西|美国加利福尼亚|加拿大|中国|哥伦比亚|美国科罗拉多|刚果|哥斯达黎加|厄瓜多尔|萨尔瓦多|萨尔瓦多与危地马拉|埃塞俄比亚|法国|德国|希腊|海地|洪都拉斯|印度|印尼|伊朗|意大利|日本|墨西哥|缅甸|尼泊尔|新西兰|尼加拉瓜|美国北卡罗来纳|美国俄克拉何马|巴基斯坦|秘鲁|菲律宾|波兰|波多黎各|俄罗斯|卢旺达|南非|韩国|西班牙|叙利亚与黎巴嫩|塔吉克斯坦|坦桑尼亚|美国得克萨斯|荷兰|土耳其|委内瑞拉|台湾|土耳其|智利|巴布亚新几内亚|斐济|马尔代夫|美国|玻利维亚|多米尼加|危地马拉|瓦努阿图|泰国|阿拉斯加|汤加|台湾附近|阿根廷|朝鲜|南桑威奇群岛|所罗门群岛|乌兹别克斯坦|吉尔吉斯斯坦|缅甸|马来西亚|挪威|沙特阿拉伯|英国|蒙古|冰岛|帕劳|格鲁吉亚|阿根廷'.split('|')))
NAMES={'article':'期刊论文','preprint':'预印本','conference':'会议资料','report':'研究简报','data':'数据集'}
def write_site(path,payload):
    dst=OUT/path;dst.parent.mkdir(parents=True,exist_ok=True)
    dst.write_text(payload if isinstance(payload,str)else pack(payload),encoding='utf-8')
def safe(s):return html.escape(str(s),quote=True)
def fmt_day(e):return asdate(e['t']).astimezone(BJ).date().isoformat()
def title(e,case):
    s=e['solutions'];cn=s.get('cenc',{}).get('place','');reg=s.get('emsc',{}).get('place','')
    near=s.get('usgs',{}).get('place','')
    other=s.get('noaa',{}).get('place','')
    if case:return case['zh'],case['en']
    english=re.sub(r'^(?:\d+(\.\d+)? km [NESW]+ of )','',near).strip()
    en=english or reg or other
    if cn:
        cn=cn.replace('自治区','').replace('维吾尔','').replace('壮族','').replace('回族','').replace('省','')
        if len(cn)>15:cn=re.sub(r'(土家族|苗族|布依族|彝族|哈萨克|藏族|蒙古族|白族|自治)','',cn)
    zh=cn or REG.get(reg) or COUNTRIES.get(other.split(':')[0]) or COUNTRIES.get(en.split(', ')[-1]) or reg or en
    if not en:en=' '.join(z.capitalize() for z in __import__('pypinyin').lazy_pinyin(cn))
    return zh,en
def summary_event(e,ix,papers):
    c=ix.special.get(e['id']);zh,en=title(e,c)
    region=e['solutions'].get('emsc',{}).get('place','')
    al=set(c['aliases']if c else [])
    for s in e['solutions'].values():
        if s['place'] and s['place'] not in (zh,en):al.add(s['place'])
    if e['cn'] or c:al.add(pinyin(zh))
    tagcount=Counter(k for p in papers for k in p['tags'])
    kinds=Counter(x['kind']for x in papers)
    d=dict(i=e['id'],src=e['src'],d=fmt_day(e),u=e['t'][:10],z=zh,e=en,m=e['m'],mt=magnitude(e).split()[0],
          lat=round(e['lat'],3),lon=round(e['lon'],3),a=sorted(al),k=dict(kinds),g=dict(tagcount),n=len(papers),
          alt=sorted(set(v['m']for v in e['solutions'].values())),new=max((pub_day(p) for p in papers if p['kind'] in ('article','preprint')),default=''))
    techniques=sorted({name for p in papers for name in p.get('terms',[])})
    if e['m']>=6.5:d['origin']=e['t']
    if techniques:d['tech']=techniques
    if e.get('geoscope',{}).get('files',{}).get('samples'):d['waveArchive']=1
    d['ids']=sorted({str(v['id']) for v in e['solutions'].values() if v.get('id')} |
                    {e[src]['id'] for src in ('gfz','gcmt','isc','geoscope') if e.get(src)})
    # Stable across display order, translation edits, and new supporting files.
    research=sorted((p['kind'],revision_key(p),sorted(revision_key(v)for v in p.get('versions',[]) if v['kind']in ('article','preprint')))for p in papers if p['kind'] in ('article','preprint'))
    if research:d['researchKey']=hashlib.sha256(pack(research).encode()).hexdigest()[:16]
    # One exact publication day per grouped article or standalone preprint.
    # Integer calendar days let a tab recompute rolling counts at midnight
    # even when only the source-check timestamp changed.
    days=publication_days(papers)
    if days:d['pubDays']=days
    if e.get('indexedAt'):d['indexedAt']=e['indexedAt']
    sig=e['solutions'].get('usgs',{}).get('sig')
    if isinstance(sig,(float,int)) and sig>0 and e['m']>=6.5:d['sig']=sig
    if e['cn']:d['cn']=1
    if c:d['f']=1
    if e.get('wave'):d['w']=e['wave']['valid']
    if 'finite-fault'in e['solutions'].get('usgs',{}).get('products',[]):d['finite']=1
    if c and c.get('series'):d['s']=c['series']
    return d
def full_url(p):
    return SITE+'e/'+str(p['events'][0])+'/?paper='+url.quote(p['id'],safe='')
def pub_day(p):
    return p['date'] if p.get('basis')not in ('seen','registered') else ''
def publication_days(rows):
    epoch=datetime(1970,1,1)
    return sorted((datetime.fromisoformat(pub_day(p))-epoch).days for p in rows
                  if p['kind'] in ('article','preprint') and len(pub_day(p))==10)
def comparison_index(papers,revision):
    """Only grouped articles and independent preprints contribute to either axis."""
    topics=defaultdict(Counter)
    shared=Counter()
    for p in papers:
        if p['kind'] not in ('article','preprint'):continue
        ids=sorted(set(p['events']))
        for i in ids:topics[i].update(sorted(set(p['tags'])))
        for a,b in combinations(ids,2):shared[f'{a}-{b}']+=1
    return dict(revision=revision,topics=dict(topics),shared=shared)
def sort_key(p):
    return (pub_day(p),p['added'],p['id'])
def revision_key(p):
    return p['id']+('@v'+str(p['revision']) if p.get('revision',1)>1 else '')
def rss(title,desc,page,link,items):
    esc=xml_escape
    parts=['<?xml version="1.0" encoding="UTF-8"?>','<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>',
           '<title>'+esc(title)+'</title><link>'+esc(SITE+page)+'</link>',
           '<description>'+esc(desc)+'</description><language>zh-CN</language>',
           '<atom:link href="'+esc(SITE+link)+'" rel="self" type="application/rss+xml"/>']
    for name,urlstr,guid,day,body in items[:50]:
        parts.append('<item><title>'+esc(name)+'</title><guid isPermaLink="false">'+esc(guid)+'</guid><link>'+esc(urlstr)+'</link>')
        if day:
            dt=asdate(day) if 'T'in day else datetime.fromisoformat(day[:10]).replace(tzinfo=BJ).astimezone(UTC)
            parts.append('<pubDate>'+format_datetime(dt,usegmt=True)+'</pubDate>')
        parts.append('<description>'+esc(body)+'</description></item>')
    parts.append('</channel></rss>')
    write_site(link,'\n'.join(parts))
def change_order(p):
    return p['changed'],p.get('changedAt',''),pub_day(p),p['id']
def dated_science(rows,through,days=30):
    first=(datetime.fromisoformat(through)-timedelta(days=days-1)).date().isoformat()
    return [p for p in rows if p['kind']in ('article','preprint') and len(pub_day(p))==10 and first<=p['date']<=through]
def feed(path,rows,name,events,pathMore='',published=False,journal=''):
    r=sorted(rows,key=sort_key if published else change_order,reverse=True)
    items=[]
    for p in r[:50]:
        e=events[p['events'][0]] if p['events'] else {'z':'专题研究'}
        cn=p['title']if chinese(p['title'])else p.get('translation')or p['title']
        target=(pathMore or 'e/'+str(e['i'])+'/')+'?paper=' if p['events'] else '?tab=library&'+('q='+journal if journal else 'kind='+p['kind'])+'&paper='
        link=SITE+target+url.quote(p['id'],safe='')
        info=[p['title'],p.get('translation'),', '.join(p.get('authors',[])),p['journal']+' · '+p['date'],p.get('zh'),p.get('en')]
        text=''.join('<p>'+safe(z)+'</p>'for z in info if z)+'<p><a href="'+safe(href(p))+'">访问原文</a></p>'
        items.append(('【'+NAMES[p['kind']]+'】'+(('多震例 · ' if len(p['events'])>10 else e['z']+' · ') if not pathMore else '')+cn,link,'quakeatlas:'+(p['id'] if published else revision_key(p)),p['date'] if published else p.get('changedAt',p['changed']),text))
    if journal:
        rss(name+' · QuakeAtlas','地震与海啸研究，按发表日期列出最近 50 篇，含未关联震例的专题研究。','?tab=library&q='+journal,path,items)
    else:
        rss(name+' · QuakeAtlas','近 30 天公开的期刊论文与独立预印本，按发表日期排序。' if published else '按入库与版本更新排序，发表日期见条目正文。',pathMore,path,items)
def page(frame,title,desc,path,version,preview=''):
    root='../'*path.count('/') if path else ''
    vals=dict(ROOT=root,TITLE=safe(title),DESC=safe(desc),CANON=safe(SITE+path),VERSION=version,PREVIEW=preview,BASE=safe(SITE))
    return re.sub(r'@@([A-Z]+)@@',lambda m:vals[m[1]],frame)
def slim(p):
    # There is no event file to open for unlinked research. Keep its full
    # public note in the same journal/search shard for stable DOI links.
    if not p['events']:
        item={**p,'versions':[v['id']for v in p.get('versions',[])]}
        if item['versions']:item['versionDetails']=p['versions']
        return item
    q={k:v for k,v in p.items() if k in ('title','translation','authors','id','kind','journal','tags','terms','events','date','added','basis','url','model','changed','changedAt','revision','zh','depositType')}
    q['versions']=[v['id']for v in p.get('versions',[])]
    if 'zh'in q:q['zh']=q['zh'][:132]
    return q
def journal_bins(papers,counts):
    """Keep exact journal lookups separate from the full text search path.

    Each raw venue is in a single file. The client unions verified bilingual
    names and print/online ISSNs before choosing the necessary files.
    """
    shelf=defaultdict(list)
    slots={name:hashlib.sha256(name.encode()).digest()[0]%128 for name in counts}
    for p in papers:
        if p['kind']=='article':shelf[slots[p['journal']]].append(slim(p))
    paths={}
    for i,items in sorted(shelf.items()):
        data=pack(items)
        paths[i]='by-journal/'+hashlib.sha256(data.encode()).hexdigest()[:15]+'.json'
        write_site(paths[i],data)
    # Slots are parallel to the distinct, sorted raw publication titles.
    return dict(slots=[slots[name]for name in sorted(counts)],paths=paths)

def title_key(title):
    """Match site/search.js exactly, including accented and superscript characters."""
    return ''.join(c for c in unicodedata.normalize('NFKD',title).lower() if c.isalnum())

def title_parts(blocks):
    # Store only a short routing key, never duplicate article content.
    # Equal titles can belong to multiple versions in the very same part.
    index=defaultdict(dict)
    for i,rows in sorted(blocks.items()):
        for p in rows:
            for name in sorted({title_key(p[k]) for k in ('title','translation') if p.get(k)}):
                if not name:continue
                digest=hashlib.sha256(name.encode()).hexdigest()
                index[digest[:2]].setdefault(digest[2:20],[]).append(i)
    return index

def title_files(blocks):
    paths={}
    for key,part in title_parts(blocks).items():
        data=pack(part)
        paths[key]='by-title/'+hashlib.sha256(data.encode()).hexdigest()[:15]+'.json'
        write_site(paths[key],data)
    return paths

def weighted(p):
    return (p['kind'] in ('article','preprint'),bool(set(p['tags'][:2]) & {'tsunami','bp','multi','swot','geodesy','source','waveform','rupture','aftershock'}))
def build():
    if OUT.exists():shutil.rmtree(OUT)
    shutil.copytree(ROOT/'site',OUT)
    write_site('.nojekyll','')
    events=list(jsonlines(DATA/'events.jsonl'))
    ix=Index(events)
    works=files()
    subjects=serials.load()
    quality=reading_guard.audit_snapshot((works,subjects),read(CONFIG/'titles.json',{}))
    papers=grouped(works)
    if set(subjects)&set(works):raise ValueError('A linked study remains in the subject index')
    by_subject=grouped(subjects)
    library=papers+by_subject
    quality['chineseOnly']=reading_guard.project_notes(library)
    unconfirmed=leads.by_event(works,events,read(DATA/'status.json',{}).get('withdrawn',{}))
    day=now().astimezone(BJ).date().isoformat()
    for p in library:
        # Keep deposited records intact. Resolve same-name editions consistently
        # in event pages, search, per-journal shards, weekly lists and feeds.
        p['journal']=display_journal(p)
        if p['date']>day:
            p['date']=p.get('registered')or p['added'];p['basis']='registered'if p.get('registered')else 'seen'
    papers.sort(key=sort_key,reverse=True)
    library.sort(key=sort_key,reverse=True)
    by=defaultdict(list)
    for p in papers:
        for i in p['events']:by[i].append(p)
    events.sort(key=lambda e:(e['t'],e['id']),reverse=True)
    atlas={e['id']:summary_event(e,ix,by[e['id']])for e in events}
    import ruptures
    examples=ruptures.load(ix) if {ruptures.ARTICLE,ruptures.DATASET}<=works.keys() else {}
    for ident in examples:atlas[ident]['imaging']=1
    for key,clue in read(CONFIG/'watch.json',[]):
        if key in ix.bykey:
            e=atlas[ix.bykey[key]]
            e['f']=1
            e.setdefault('tracked',[]).append(clue)
    state=read(DATA/'status.json',{})
    totals=Counter(p['kind']for p in library)
    frame=(ROOT/'site'/'index.html').read_text()
    # Journal metadata can change during ingestion without a code release.
    indicators=ROOT/'site'/'metrics'/'journals.json'
    assets=hashlib.sha256()
    for asset in sorted((ROOT/'site').rglob('*')):
        if asset.is_file() and asset!=indicators and not asset.name.startswith('.'):
            assets.update(asset.relative_to(ROOT/'site').as_posix().encode())
            assets.update(asset.read_bytes())
    version=assets.hexdigest()[:10]
    source_info={k:dict(name=v[0],url=v[1],**state.get('checks',{}).get(k,{}))for k,v in SOURCES.items()}
    meta=dict(version=version,readingQuality=quality,events=len(events),counts=dict(totals),records=len(library),identifiers=len(works)+len(subjects),
        subjects=len(by_subject),linked=len(papers),addedSubjects=state.get('addedSubjects',0),
        translations=sum(bool(p.get('translation'))for p in library),notes=sum(bool(p.get('zh') and p.get('en'))for p in library),
        wave=sum(1 for e in events if e.get('wave')),covered=len(by.keys()&{i for i in by if len(by[i])}),
        topics=[x[:3]for x in TOPICS],at=state.get('at'),added=state.get('added'),addedEvents=state.get('addedEvents'),sources=source_info)
    priority={code:[p for p in library if serials.venue(p)==code] for code in serials.VENUES}
    meta['priority']={code:{'papers':len(rows),'linked':sum(bool(p['events']) for p in rows),
                  'journal':serials.VENUES[code][0]} for code,rows in priority.items()}
    addresses=read(CONFIG/'work-redirects.json',{})
    # Corrections only apply to retired IDs. Never mask a live record.
    meta['workRedirects']={old:new for old,new in addresses.items()
                           if old not in works and old not in subjects and (new in works or new in subjects)}
    meta['warehouseAudit']=warehouse_archive.summary(read(warehouse_archive.REPORT))
    meta['depositAudit']=deposits.summary(read(deposits.REPORT))
    meta['journalAudit']=audit_serials.summary(read(audit_serials.REPORT))
    coverage=catalogue_audit.compact(read(catalogue_audit.REPORT),library)
    coverage['publisherIssues']=publisher_issues.compact(read(publisher_issues.PATH))
    coverage['dzyj']=dzyj.inventory(read(CONFIG/'dzyj-issues.json'))
    path='coverage-'+hashlib.sha256(pack(coverage).encode()).hexdigest()[:15]+'.json'
    meta['catalogueAudit']=dict(start=coverage['start'],through=coverage['through'],titles=len(coverage['rows']),path=path)
    write_site(path,coverage)
    meta['catalogues']={name:sum(name in e for e in events)for name in ('gfz','gcmt','isc','geoscope')}
    meta['catalogues']['samples']=sum(bool(x.get('waveArchive')) for x in atlas.values())
    meta['catalogues']['gfzMT']=sum(bool(e.get('gfz',{}).get('mt'))for e in events)
    meta['catalogues']['iscQueue']=len(state.get('iscQueue',{}))
    meta['observations']=observatories.generate(events,write_site)
    for event in events:
        tid=str(event.get('wave',{}).get('id'))
        row=atlas[event['id']]
        if tid in meta['observations']['reports']:row['pmel']=1
        if tid in meta['observations']['bySeries']:row['seaSeries']=1
    collection=geonet.generate(works,write_site)
    if collection:meta['geonet']=collection
    if series:=myanmar.generate({**works,**subjects},write_site):meta['gcap']=series
    meta['products'],sourced=source_products.generate(events)
    for i,assets in sourced.items():
        if 'comet' in assets:atlas[i]['comet']=1
        if 'finiteModels'in assets:atlas[i]['finite']=1
        for key in ('gsi','aria'):
            if key in assets:
                atlas[i][key]=len(assets[key])
                atlas[i]['ids']=sorted(set(atlas[i]['ids'])|{a['code'].rstrip('/') for a in assets[key]})
        if 'nglOffsets'in assets:
            atlas[i]['nglOffsets']=len(assets['nglOffsets'])
            if tables:=sum(v['role']=='table' for v in assets['nglOffsets']):atlas[i]['offsetTables']=tables
            names={v['file'].split('/')[-1]for v in assets['nglOffsets']}
            atlas[i]['ids']=sorted(set(atlas[i]['ids'])|names)
        if 'aria'in assets and any('nisar'in name.lower() and kind!='docs'
                                    for issue in assets['aria']for name,_,kind in issue['files']):
            atlas[i]['nisar']=1
        if 'coseis'in assets:
            frames=assets['coseis']
            atlas[i]['coseis']=len(frames)
            if any('optical'in f for f in frames):atlas[i]['s2']=1
            atlas[i]['ids']=sorted(set(atlas[i]['ids'])|{v['name'] for v in frames})
        if 'esm'in assets:
            atlas[i]['esm']=assets['esm']['stations']
            atlas[i]['ids']=sorted(set(atlas[i]['ids'])|{assets['esm']['id']})
        if 'nied'in assets:
            atlas[i]['nied']=1
            atlas[i]['ids']=sorted(set(atlas[i]['ids'])|{v['file'] for v in assets['nied'] if v.get('file')})
        if 'nzSlip'in assets:
            atlas[i]['nzSlip']=1
            atlas[i]['ids']=sorted(set(atlas[i]['ids'])|{v['linked'] for v in assets['nzSlip']})
    meta['historyCheck']=read(DATA/'history-check.json')
    receipts=read(DATA/'origin.json',{})
    meta['origin']=receipts.get('changes',[])[:8]
    meta['probes']=receipts.get('probes',{})
    meta['lastDeep']=state.get('deep')
    meta['runs']=state.get('runs',[])[:14]
    meta['byPaper']=sum(1 for e in events if e.get('discovered'))
    meta['terms']=list(TERMS)
    meta['ai']=state.get('ai',{})
    meta['journalKey']=read(indicators)['catalogue']
    stamp=hashlib.sha256()
    stamp.update(indicators.read_bytes())
    stamp.update(pack(meta['catalogueAudit']).encode())
    stamp.update(pack(meta['observations']).encode())
    stamp.update(pack(meta['historyCheck']).encode())
    # Poll receipts follow meta.at. A timestamp alone must not invalidate
    # the searchable index or interrupt someone already reading a paper.
    stamp.update(pack(meta['readingQuality']).encode())
    if collection:stamp.update(geonet.FILE.read_bytes())
    if series:stamp.update(myanmar.FILE.read_bytes())
    stamp.update(pack(meta['products']).encode())
    if serials.FILE.is_file():stamp.update(serials.FILE.read_bytes())
    for f in [DATA/'events.jsonl',*([leads.PATH] if leads.PATH.is_file() else []),*sorted((DATA/'works').glob('*.jsonl')),*sorted(CONFIG.glob('*.json')),*sorted(CONFIG.glob('*.tsv'))]:stamp.update(f.read_bytes())
    meta['revision']=stamp.hexdigest()[:14]
    meta['redirects']=read(CONFIG/'redirects.json',{})
    meta['finite']=sum(1 for e in atlas.values()if e.get('finite'))
    meta['major']=sum(int(max(v['m']for v in e['solutions'].values())>=6.5)for e in events)
    write_site('catalog.json',dict(meta=meta,events=list(atlas.values())))
    write_site('meta.json',meta)
    write_site('release.json',{k:meta[k] for k in ('version','revision','at')})
    write_site('comparison.json',comparison_index(papers,meta['revision']))
    print('Index',len(atlas),len(library),totals,'translated',meta['translations'],'bilingual',meta['notes'])
    def preview(title,ps):
        content=''.join('<li><a href="'+safe(href(p))+'">'+safe(p['title'])+'</a> · '+safe(p['journal'])+'</li>' for p in ps[:8])
        return '<h1>'+safe(title)+'</h1><ul>'+content+'</ul>'
    latest=[p for p in papers if p['kind']in ('article','preprint') and p['basis'] not in ('seen','registered')]
    recent=[p for p in latest if weighted(p)==(True,True)]
    write_site('recent.json',[slim(p)for p in recent[:45]])
    changes=sorted((p for p in papers if p['kind'] in ('article','preprint')),key=change_order,reverse=True)
    write_site('additions.json',[slim(p)for p in changes[:30]])
    # Serve the title picker and first page before downloading every search shard.
    # Include ties on the boundary day so the client's identifier ordering wins.
    journal_counts=Counter(p['journal']for p in library if p['kind']=='article')
    opening=sorted((p for p in library if p['basis'] not in ('seen','registered')),key=lambda p:p['date'],reverse=True)
    dated_articles=[p for p in opening if p['kind']=='article']
    cutoff=dated_articles[min(11,len(dated_articles)-1)]['date'] if dated_articles else '9999'
    write_site('library-preview.json',dict(revision=meta['revision'],titles=sorted(journal_counts.items()),bins=journal_bins(library,journal_counts),
        rows=[slim(p) for p in opening if p['date']>=cutoff]))
    # A newly inserted work changes only its own content-addressed shard.
    blocks=defaultdict(list)
    for item in library:blocks[int(hashlib.sha256(item['id'].encode()).hexdigest()[:6],16)%32].append(item)
    shards=[]
    for i in sorted(blocks):
        part=blocks[i]
        data=pack([slim(p)for p in part])
        name='search/'+hashlib.sha256(data.encode()).hexdigest()[:15]+'.json'
        write_site(name,data);shards.append(name)
    write_site('manifest.json',shards)
    write_site('bookmarks.json',dict(parts=shards,revision=meta['revision'],titles=title_files(blocks),versions={
        v['id']:i for i,part in blocks.items() for p in part for v in p.get('versions',[])
    }))
    front='震例文库 · QuakeAtlas | 地震与海啸文献检索'
    desc='按震例查找 2000 年以来的地震和海啸研究，追踪期刊论文、预印本、机构简报与数据集。'
    write_site('index.html',page(frame,front,desc,'',version,preview('震例文库',recent)))
    # A date-addressable bulletin loads one or two small monthly files, not the whole search index.
    through=asdate(meta['at']).astimezone(BJ).date().isoformat() if meta.get('at') else day
    per_month=defaultdict(list)
    for p in latest:
        if len(pub_day(p))!=10 or p['date']>through:continue
        item={k:p[k] for k in ('id','events','date','kind','title','translation','journal','tags','url','zh','en','basis','model') if p.get(k)}
        item['author']=next(iter(p.get('authors',[])),'')
        item['count']=p.get('authorCount') or len(p.get('authors',[]))
        per_month[p['date'][:7]].append(item)
    for m,rows in per_month.items():write_site('weekly/months/'+m+'.json',rows)
    write_site('weekly/dates.json',{'through':through,'months':sorted(per_month)})
    headline='一周震例文献 · QuakeAtlas'
    cards=dated_science(papers,through,7)
    template=frame.replace('@@CANON@@feed.xml','@@BASE@@recent.xml')
    write_site('weekly/index.html',page(template,headline,'按震例查看近 7 天发表的论文和预印本。可选择日期回看，复制附有震例链接的简报。','weekly/',version,preview(headline,cards)))
    routes=read(CONFIG/'routes.json',{})
    research_link='<link rel="alternate" type="application/rss+xml" href="@@CANON@@papers.xml" title="QuakeAtlas · 本震例 · 论文与预印本">'
    detail_template=frame.replace('</head>',research_link+'\n</head>')
    for e in events:
        i=e['id'];ev=atlas[i];rows=by[i];path=f'e/{i}/';year=ev['d'][:4]
        title=f"{year} {ev['z']} · {magnitude(e)} · 震例文库"
        summary=f"{ev['d']}（北京时间）{ev['e']} · 已收录期刊论文 {ev['k'].get('article',0)} 篇、预印本 {ev['k'].get('preprint',0)} 篇。查看研究方法、双语导读与原始来源。"
        write_site(path+'index.html',page(detail_template,title,summary,path,version,preview(title,rows)))
        info=dict(event={**e,**sourced.get(i,{})},display=ev,searchNames=label_list(e,ix.special)[:5])
        if i in examples:info['imaging']=examples[i]
        if unconfirmed.get(i):info['leads']=unconfirmed[i]
        if lookup:=state.get('lookups',{}).get(str(i)):info['lookup']=lookup
        if route:=routes.get(str(i)):
            visible={v['id'] for p in rows for v in [p]+p.get('versions',[])}
            retired=state.get('withdrawn',{})
            links=[s for s in route['items'] if s[0] not in retired]
            assert all(s[0]in visible for s in links),i
            if len(links)>=2:info['compare']={**route,'items':links}
        write_site(path+'info.json',info)
        if rows:write_site(path+'papers.json',rows)
        feed(path+'feed.xml',rows,year+' '+ev['z']+'地震',atlas,path)
        feed(path+'recent.xml',dated_science(rows,through),year+' '+ev['z']+' · 近 30 天新发表',atlas,path,published=True)
        feed(path+'papers.xml',[p for p in rows if p['kind']in ('article','preprint')],year+' '+ev['z']+' · 论文与预印本',atlas,path)
    feed('recent.xml',dated_science(papers,through),'最近 30 天发表',atlas,published=True)
    feed('sources.xml',dated_science(recent,through),'震源与观测专题 · 最近 30 天',atlas,published=True)
    feed('conferences.xml',[p for p in papers if p['kind']=='conference'],'会议摘要与会议论文',atlas)
    feed('all-preprints.xml',[p for p in library if p['kind']=='preprint'],'独立预印本 · 含专题',atlas)
    feed('reports.xml',[p for p in library if p['kind']=='report'],'研究报告 · 含专题',atlas)
    feed('preprints.xml',[p for p in papers if p['kind']=='preprint'],'独立预印本',atlas)
    for code,rows in priority.items():
        dated=[p for p in rows if len(pub_day(p))==10 and p['date']<=through]
        feed('journals/'+code+'.xml',dated,code.upper()+' · 地震与海啸',atlas,published=True,journal=code.upper())
    feed('journals.xml',[p for p in papers if p['kind']=='article'],'期刊论文',atlas)
    feed('feed.xml',[p for p in papers if p['kind']in ('article','preprint')],'震例文库 · 论文与预印本',atlas)
    for k,n,_ in meta['topics']:
        feed(f'feeds/{k}.xml',[p for p in papers if k in p['tags']and p['kind']in ('article','preprint')],n,atlas)
    for old,current in read(CONFIG/'redirects.json',{}).items():
        assert int(old) not in atlas and current in atlas
        target=f'../{current}/'
        write_site(f'e/{old}/index.html',f'<!doctype html><meta charset="utf-8"><title>震例已合并</title><meta http-equiv="refresh" content="0;URL={target}"><a href="{target}">查看合并后的震例</a>')
        for name in ('feed','papers','recent'):
            write_site(f'e/{old}/{name}.xml',(OUT/f'e/{current}/{name}.xml').read_text())
    rss('震例文库 · 新增震例','订阅新加入追踪的震例。','','events.xml',[
        (ev['z']+' · '+ev['mt']+' '+str(ev['m']),SITE+'e/'+str(i)+'/',f'quakeatlas:event:{i}',ev.get('indexedAt',ev['d']),'发震日期（北京时间） '+ev['d']+' · '+ev['e'])for i,ev in sorted(atlas.items(),reverse=True)[:50]])
    write_site('404.html','<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>未找到震例</title><p>未找到这个地址，请回到<a href="'+safe(SITE)+'">震例文库</a>按日期或地名查找。</p></html>')
    write_site('sitemap.xml','<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/1.0">'+''.join('<url><loc>'+SITE+f+'</loc></url>' for f in ['']+[f'e/{i}/'for i in atlas])+'</urlset>')
if __name__=='__main__':build()
