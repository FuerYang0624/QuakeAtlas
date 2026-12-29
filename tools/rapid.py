"""Public author releases. The date in each heading is an origin date, not a publication date."""
from __future__ import annotations
from china import soup,val
from metadata import *
from associate import mags,matchesmag,topics,day_variants
from catalogue import distance
HOME='https://pku-geophysics-source.group/'
NAME='地球物理震源学术信息分享'
SAFE=re.compile(r'/htmls/20[0-9]{6}[0-9A-Za-z_-]*\.html')
def cards(body):
    seen=set()
    for a in soup(body).select('a.earthquake-card'):
        rel=a.get('href','')
        if not SAFE.fullmatch(rel) or rel in seen:continue
        zh=val(a,'h3');en=val(a,'.earthquake-card-en')
        m=re.search(r'(20\d\d)[年/-](\d{1,2})[月/-](\d{1,2})',zh)
        if not m or not '地震'in zh:continue
        try:day=datetime(*map(int,m.groups())).date().isoformat()
        except ValueError:continue
        seen.add(rel)
        yield dict(id='pku-'+rel[7:-5].lower(),kind='report',title=zh,translation=en,url=url.urljoin(HOME,rel),
             journal=NAME,authors=[],sources=['团队发布页'],basis='seen',date=now().date().isoformat(),_eventDay=day)
    if not seen:raise ValueError('Unrecognized model archive')

def describe(p,body):
    b=soup(body)
    if not b.select_one('article'):return
    content=[]
    for node in b.select('article p'):
        t=text(node.get_text('',strip=True))
        m=re.search(r'(?:提供者|作者|模型提供|研究人员|供稿)[:：]\s*(.*)',t)
        if m:
            people=re.split(r'[,，、;；\s]+',m[1])
            p['authors']=list(dict.fromkeys(n for n in people if re.fullmatch(r'[\u3400-\u9fff]{2,5}',n)))
            continue
        if '下载'in t or len(t)<15 or t.startswith(('http','图','引用','参考文献')):continue
        content.append(t)
    extract=' '.join(content)
    if len(extract)>100:p['_abstract']=extract[:2200]
def fetch(probe,known):
    rows=list(cards(get(HOME,text=True,timeout=25,attempts=2)))
    urls={p.get(k)for p in known.values()for k in ('url','mirror')}
    fresh=[r for r in rows if r['url']not in urls]
    for p in probe.batches(fresh,3,lambda x:x['id']):
        try:
            time.sleep(3.5)
            describe(p,get(p['url'],text=True,timeout=18,attempts=1))
        except Exception as exc:
            probe.issue(exc);break
    probe.accept(fresh,len(rows))
def origin_match(p,index):
    """Use only for a dated event heading on the team's model list."""
    if '_eventDay' not in p or not p.get('url','').startswith(HOME+'htmls/'):return {}
    day=p['_eventDay'];m=mags(p['title'])
    times=re.search(r'/htmls/(\d{14})',p['url'])
    if times:
        dt=datetime.strptime(times[1],'%Y%m%d%H%M%S')
        matches=[i for i,e in index.e.items() if any(abs((dt.replace(tzinfo=tz)-asdate(e['t'])).total_seconds())<=8 for tz in (UTC,BJ)) and (not m or min(abs(e['m']-v)for v in m)<.6)]
        if len(matches)==1:return {matches[0]:'团队发布页 · 时刻核对'}
    possible=[]
    for i,e in index.e.items():
        ds=set(index.days[i])|{asdate(e['t']).astimezone(BJ).date().isoformat()}
        if day not in ds:continue
        if m and not matchesmag(e,m):continue
        if not m and e['m']<5.5:continue
        possible.append(i)
    if not possible:return {}
    if '双'in p['title'] and len(possible)==2 and m and distance(*(index.e[k]for k in possible))<75:
        return {i:'双震序列 · 共同研究'for i in possible}
    match=index.assign({**p,'title':p['title']+' '+p.get('translation','')})
    verified={i:match[i]for i in possible if i in match}
    if len(verified)==1:return verified
    if len(possible)==1 and m:return {possible[0]:'团队发布页 · 日期 · 震级'}
    return {}
def archived(cache):
    page=cache/'raw/bjue'
    if not page.exists():return
    for p in cards(page.read_text()):
        f=cache/'pku'/p['url'].split('/')[-1]
        if f.exists():describe(p,f.read_text())
        yield p
