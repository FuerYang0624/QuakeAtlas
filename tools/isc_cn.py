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
    return record('ISC',key,'article',title,people,journal,year,'published')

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
            probe.accept([row] if ok else [],1)
            if ok:pending.pop(row['id'],None)
        except Exception as exc:
            probe.issue(exc)
            if isinstance(exc,RateLimited) or len(probe.problems)>=2:break
