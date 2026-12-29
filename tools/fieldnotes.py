"""CEA technical reports, including rapid models. Never counted as research articles."""
from __future__ import annotations
import re,time
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from metadata import RateLimited, get, record, text, valid_date

IGP='中国地震局地球物理研究所'
GEC='中国地震局地球物理勘探中心'
HOMES={'igp':(IGP,'https://www.cea-igp.ac.cn/kydt/index.html'),
       'gec':(GEC,'https://www.gec.ac.cn/index/list-7.html')}
LINK={'igp':re.compile(r'https://www\.cea-igp\.ac\.cn/kydt/(\d{4,9})\.html'),
      'gec':re.compile(r'https://www\.gec\.ac\.cn/index/view-(\d{3,9})\.html')}
MAG=re.compile(r'(?:\bM[ws]?|震级)?\s*[4-9](?:\.\d)?\s*级\s*(?:大)?地震|[4-9]\.\d\s*(?:地震|强震)|M[ws]?\s*[4-9]\.\d',re.I)
TECH=re.compile(r'成果进展|精定位|余震序列|震源|同震|破裂|应急产出|断裂|震区.+?结构|速度结构|发震|地震构造|地球物理(?:探测|特征)|场地放大|科学考察成果|地震动|反演|震后形变|海啸模拟')
STOP=re.compile(r'培训|研讨会|课题|项目|调研|慰问|收官|演练|动员|近日发表|讲座|获奖|出发|顺利通过|圆满|喜报|推进会|参加|参加了|召开|部署会|批示')
def eligible(k,title):
    if not MAG.search(title) or STOP.search(title):return False
    if k=='igp':return bool(re.search('科技支撑(?:工作)?简报|科技应急(?:工作)?简报|地震应急科研简报',title))
    return bool(TECH.search(title))

def listing(k,html):
    b=BeautifulSoup(html,'html.parser')
    result={};structure=False
    for a in b.select('a[href]'):
        address=urljoin(HOMES[k][1],a['href'])
        m=LINK[k].fullmatch(address)
        if not m:continue
        structure=True
        title=text(a.get('title')or a.get_text(strip=True))
        if eligible(k,title):result[k+'-'+m[1]]=address
    if not structure:raise ValueError('No technical bulletin directory')
    return result

def detail(k,href,html):
    ok=LINK[k].fullmatch(href)
    if not ok:raise ValueError('Unknown technical bulletin URL')
    institution=HOMES[k][0]
    doc=BeautifulSoup(html,'html.parser')
    h=doc.select_one('.newsinfo .title' if k=='igp' else 'title')
    box=doc.select_one('.newsinfo .info_Z' if k=='igp' else '.fuwena')
    published=re.search(r'发布时间\s*[:：]\s*(20\d\d-\d\d-\d\d)',doc.get_text(' ',strip=True))
    if not(h and box and published):raise ValueError('Technical bulletin missing fields')
    title=text(h.get_text(strip=True),340).removesuffix(institution).rstrip(' -–—')
    date=valid_date(published[1])
    if not date or not eligible(k,title):raise ValueError('Invalid bulletin header')
    # Keep transient scientific text only, never the footer or contact information.
    content=box.get_text('',strip=True)
    content=re.split(r'联系|技术咨询|数据获取|参考文献|电子邮箱|邮箱|[Ee]-?[Mm]ail|供稿|审核|网站标签|声明[:：]|版权',content)[0]
    content=re.sub(r'https?://[^\s)）]+|[^\s，。]+@[^\s，。]+',' ',content)
    content=re.sub(r'(?<=\d)\s+(?=\d)','',content)
    if len(content)<60:raise ValueError('Empty or truncated scientific bulletin')
    return record('机构官网',k+'-'+ok[1],'report',title,[institution],institution,date,'issued',content[:3200],url=href)

def match(p,index):
    """CENC reports use Beijing time even for earthquakes in the Americas.
    Prefer a complete origin over assigning a similarly named earthquake."""
    from catalogue import distance
    from fetch import datetime,BJ,asdate
    if not LINK['igp'].fullmatch(p.get('url','')):return {}
    t=re.sub(r'\s+','',p.get('_abstract','')[:260])
    stamp=re.search(r'北京时间[,:，：]?(\d{4})年(\d{1,2})月(\d{1,2})日(\d{1,2})时(\d{1,2})分(?:(\d{1,2})秒)?',t)
    loc=re.search(r'(南|北)纬(\d+(?:\.\d+)?)(?:度|°)?[,，、]?(东|西)经(\d+(?:\.\d+)?)',t)
    m=re.search(r'([4-9]\.\d)级(?:大)?地震',re.sub(r'\s+','',p['title']))
    if not (stamp and loc and m):return index.assign(p)
    try:origin=datetime(*[int(v or 0)for v in stamp.groups()],tzinfo=BJ)
    except ValueError:return {}
    place=dict(lat=float(loc[2])*(-1 if loc[1]=='南'else 1),lon=float(loc[4])*(-1 if loc[3]=='西'else 1))
    if abs(place['lat'])>90 or abs(place['lon'])>180:return {}
    options=[]
    for n,e in index.e.items():
        for s in e['solutions'].values():
            diff=(asdate(s['t'])-origin).total_seconds()
            if not -12<=diff<=(12 if stamp[6]else 71):continue
            if abs(s['m']-float(m[1]))<=.55 and distance(s,place)<=55:
                options.append(n);break
    if len(options)!=1:return {}
    return {options[0]:'机构简报 · 时刻核对 · 震中 · 震级'}

def monitor(probe,known):
    k=probe.key
    links=listing(k,get(HOMES[k][1],text=True,attempts=2,timeout=17,size=2500000))
    probe.accept([],len(links))
    fresh=[(key,href) for key,href in links.items() if key not in known]
    for key,href in probe.batches(fresh,12,lambda x:x[0]):
        try:
            time.sleep(3)
            result=detail(k,href,get(href,text=True,attempts=1,timeout=17,size=3500000))
            if result:probe.rows.append(result)
        except Exception as exc:
            probe.issue(exc)
            if isinstance(exc,RateLimited) or len(probe.problems)>1:break


def archive(k,pages=3,first=1):
    """Small reproducible retrospective run. Regular jobs only need monitor()."""
    from fetch import CACHE,write,read
    folder=CACHE/'harvest'/'fieldnotes'
    prefix=CACHE/'bulletins'/'indices'
    seen=set();failures=0
    for n in range(first,first+pages):
        address=HOMES[k][1]
        if n>1:address=address.replace('index.html',f'index_{n}.html')if k=='igp'else address+f'?tid=7&page={n}'
        cache=prefix/f'{k}-{n}.json'
        if cache.exists():html=read(cache)
        else:
            time.sleep(3)
            html=get(address,text=True,timeout=24,attempts=2,size=2500000)
            listing(k,html)
            write(cache,{'page':html})
            html={'page':html}
        html=html['page']
        links=listing(k,html)
        print(k,n,len(links),flush=True)
        for ident,href in links.items():
            if ident in seen:continue
            seen.add(ident)
            path=folder/(ident+'.json')
            if path.exists():continue
            time.sleep(3)
            try:
                p=detail(k,href,get(href,text=True,timeout=24,attempts=1,size=3500000))
                if p:write(path,p)
                failures=0
            except (OSError,ValueError)as exc:
                failures+=1
                print(ident,type(exc).__name__,getattr(exc,'code',''),flush=True)
                if failures>=3:return
        next_path=f'index_{n+1}.html' if k=='igp'else f'page={n+1}'
        if next_path not in html:break

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('source',choices=HOMES)
    parser.add_argument('--pages',type=int,default=3)
    parser.add_argument('--first',type=int,default=1,help='Start at an archived public listing page')
    args=parser.parse_args()
    if not 1<=args.first<=100 or not 1<=args.pages<=40:parser.error('Use 1–40 pages per archival run.')
    archive(args.source,args.pages,args.first)
