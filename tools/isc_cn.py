"""Supplement Crossref with English-language ISC citations from Chinese serials.

Each record needs an ISC reference (including a matching printed DOI), an
allowed journal/DOI pair and a matching DOI Handle URL record.  No fabricated
publication date, translated abstract, author or claim of a full-text read.
"""
from __future__ import annotations
import re,time
from html import unescape
from fetch import get,url,err,RateLimited,now
from metadata import record
from collections import defaultdict

SERIALS={
    'Chinese J. Geophys.':('地球物理学报',r'10\.(?:6038/|3969/j\.issn\.0001-5733\.)',
                           ('www.geophy.cn','geophy.cn','manu39.magtech.com.cn','manu16.magtech.com.cn')),
    'Acta seism. sin.':('地震学报',r'10\.(?:11939/|3969/j\.issn\.0253-3782\.)',('www.dzxb.org','dzxb.org','www.dizhenxb.org.cn')),
    'Geomatics Information Sci. Wuhan Univ.':('武汉大学学报(信息科学版)',r'10\.13203/j\.whugis',('ch.whu.edu.cn','www.chndoi.org','link.cnki.net','link.oversea.cnki.net')),
    'J. Geomech.':('地质力学学报',r'10\.12090/',('journal.geomech.ac.cn',)),
    'Seismol. Geol.':('地震地质',r'10\.3969/j\.issn\.0253-4967\.',()),
}
SERIALS['Dizhen Dizhi']=SERIALS['Seismol. Geol.']
WANFANG=('doi.wanfangdata.com.cn','d.wanfangdata.com.cn')
KEY=re.compile(r'10\.(?:6038|11939|13203|3969|12090)/[a-z0-9.-]{7,96}')
CITE=re.compile(r'(.+?),\s*(20\d{2})[a-z]?\.\s*(.+?),\s*<i>([^<]+)</i>')
def archive_path(line):
    # A volume and starting page locate a candidate. A successful HTTP request
    # alone is never a publisher match.
    m=re.search(r',\s*(20\d{2})[a-z]?\..+?Chinese J\. Geophys\.,</i>\s+(\d+),\s*(\d+),\s*(\d+)',line)
    if not m:return
    y,v,n,p=map(int,m.groups())
    if not (2010<=y<=2021 and y-v==1957 and 1<=n<=12 and 0<p<20000):return
    return f'{y}-{n}-{p}'

def metadata(page):
    from bs4 import BeautifulSoup
    from metadata import text
    head=BeautifulSoup(page.partition('</head>')[0],'html.parser')
    fields={}
    for tag in head.find_all('meta'):
        key=tag.get('name','').casefold()
        if key not in ('dc.title','dc.creator','dc.description','dc.date','dc.publisher','dc.identifier'):continue
        value=text(tag.get('content',''))
        if not value:continue
        if (tag.get('xml:lang')or tag.get('lang','')).lower().startswith('en'):key+='-en'
        fields.setdefault(key,[]).append(value)
    if fields.get('dc.identifier'):return fields
    # Older pages put the DOI in the citation banner, but also list dozens
    # of OTHER DOIs in references. Only read the article header.
    body=BeautifulSoup(page[:34000],'html.parser')
    citations=body.select('.yinyongbenwen')
    labels=body.select('.article_title_cn')
    if not head.title or not citations or not labels:return {}
    banner=text(citations[0].get_text())
    m=re.search(r'\bdoi\s*:\s*(10\.(?:6038|3969)/[A-Za-z0-9.-]+)',banner,re.I)
    if not m or '地球物理学报' not in banner:return {}
    fields={'dc.identifier':[m[1].rstrip('.')],'dc.title':[text(head.title.get_text())],
            'dc.publisher':['地球物理学报'],'dc.title-en':[text(labels[-1].get_text())]}
    for elem in body.select('.abs'):
        plain=text(elem.get_text())
        if re.search('[\\u3400-\\u9fff]',plain):fields.setdefault('dc.description',[plain])
        elif len(plain)>100:fields.setdefault('dc.description-en',[plain])
    return fields

def from_journal(p,fields,ref):
    from metadata import text,doi,chinese,fold,valid_date
    from difflib import SequenceMatcher
    if not re.fullmatch(r'20\d{2}-(?:1[012]|[1-9])-[1-9]\d{0,4}',ref):return
    if p['journal']!='地球物理学报' or ref[:4]!=p['date'][:4]:return
    def first(field):return (fields.get('dc.'+field) or [''])[0]
    if first('publisher')!=p['journal'] or doi(first('identifier'))!=p['id']:return
    zh=text(first('title'),850);en=text(first('title-en'),850)
    if not chinese(zh) or not en or chinese(en) or '�' in (zh+en):return
    # Ignore punctuation differences, keep the source wording.
    a=fold(p['title']).replace(' ','');b=fold(en).replace(' ','')
    if a!=b and SequenceMatcher(None,a,b,autojunk=False).ratio()<.93:return
    ab=first('description-en') or first('description')
    if '�'in ab:ab=''
    date=valid_date(first('date'))
    if date and date[:4]!=ref[:4]:return
    people=fields.get('dc.creator-en',[])
    if (not people or len(people)!=len(p['authors']) or
            any('@'in a or len(a)>85 for a in people)):people=p['authors']
    fresh=record('期刊官网',p['id'],'article',en,people,p['journal'],date or p['date'],'published',ab,
                 translation=zh,publisherTitle=True,mirror='https://html.rhhz.net/dqwlxb/'+ref+'.htm')
    if fresh:fresh['sources']=sorted(set(p['sources'])|set(fresh['sources']))
    return fresh

def citation(key,line):
    if not KEY.fullmatch(key) or len(line)>4800:return
    parsed=CITE.match(line.strip().removeprefix('<br>').strip())
    if not parsed:return
    authors,year,title,venue=parsed.groups()
    label=unescape(venue).strip().rstrip(',')
    if label not in SERIALS or int(year)>now().year+1:return
    journal,pattern,_=SERIALS[label]
    if not re.match(pattern,key):return
    people=re.split(r'(?:,\s+and\s+|\s+and\s+|,\s+)(?=[^,.]{1,70},\s+[A-ZÀ-Ý]\.)',unescape(authors))
    if not people or any(len(a)>105 or '<' in a or ' and ' in a or not re.search(r',\s+\S',a) for a in people):return
    return record('ISC',key,'article',title,people,journal,year,'published',_archive=archive_path(line))

def accepts(row,hosts):
    if not row:return False
    key=row['id']
    for journal,pattern,sites in SERIALS.values():
        if row['journal']==journal and re.match(pattern,key):
            allowed=WANFANG if key.startswith('10.3969/') else sites
            return any(host in allowed for host in hosts)
    return False

def handle_hosts(key,doc):
    if str(doc.get('handle','')).lower()!=key or doc.get('responseCode')!=1:return []
    hosts=[]
    for v in doc.get('values',[]):
        if v.get('type')!='URL':continue
        raw=v.get('data',{}).get('value','').strip()
        # Older Acta records store their publisher URL inside an XML literal.
        if raw.startswith('<![CDATA[') and raw.endswith(']]>'):raw=raw[9:-3].strip()
        dest=url.urlsplit(raw)
        if dest.scheme in ('https','http') and not dest.username and not dest.password:
            hosts.append(dest.hostname)
    return hosts

def registered(row):
    key=row['id']
    if not KEY.fullmatch(key):return False
    try:
        doc=get('https://doi.org/api/handles/'+key,timeout=8,attempts=1,size=120000)
    except err.HTTPError as ex:
        if ex.code==404:return False
        raise
    return accepts(row,handle_hosts(key,doc))

def lookup(probe,origins,pending):
    # An accidentally conflicting citation cannot override another event's title.
    groups=defaultdict(dict)
    for ev in origins:
        for row in ev.get('cn',()):
            k=row['id']
            if k in pending and ev['id'] in pending[k]:
                groups[k][row['journal'],row['date'],row['title'].casefold()]=row
    candidates=[next(iter(group.values())) for group in groups.values() if len(group)==1]
    if not candidates:
        probe.accept([])
        return
    start=time.monotonic()
    for row in probe.batches(candidates,12,lambda p:p['id']):
        if time.monotonic()-start>=32:
            probe.issue('budget');break
        time.sleep(1.25)
        try:
            ok=registered(row)
            if ok and (ref:=row.get('_archive')) and time.monotonic()-start<22:
                try:
                    doc=get('https://html.rhhz.net/dqwlxb/'+ref+'.htm',text=True,timeout=9,attempts=1,size=4200000)
                    if isinstance(doc,str):row=from_journal(row,metadata(doc),ref) or row
                except (OSError,ValueError,TimeoutError,RateLimited):
                    pass  # A missing archive is not evidence against a registered citation.
            probe.accept([row] if ok else [],1)
            if ok:pending.pop(row['id'],None)
        except Exception as exc:
            probe.issue(exc)
            if isinstance(exc,RateLimited) or len(probe.problems)>=2:break
