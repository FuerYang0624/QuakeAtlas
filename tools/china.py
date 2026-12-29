"""Opt-in public tables of contents and published technical bulletins, no login or full texts."""
from __future__ import annotations
from bs4 import BeautifulSoup
from metadata import *

ISSUES={'whu':('武汉大学学报（信息科学版）','https://ch.whu.edu.cn/cn/article/latest'),
        'dd':('地震地质','https://www.dzdz.ac.cn/CN/0253-4967/current.shtml'),
        'dz':('地震','https://dizhen.ief.ac.cn/CN/1000-3274/current.shtml')}
IEF='https://www.ief.ac.cn/kydts/index.html'
IEF_WORDS=re.compile('震源|同震|破裂|孕震|波场|震后形变|应力|滑动分布|蕴震|速率场|变率场|应变率|地震.{0,9}模型|发震构造|震害特征|震源机制|余震序列|遥感解译|震害解译|海啸模拟|潜在断裂|构造解析')
def soup(body):return BeautifulSoup(body,'html.parser')
def val(node,sel):
    elem=node.select_one(sel)
    return text(elem.get_text(' ',strip=True)) if elem else ''
def toc(body,key):
    b=soup(body)
    rows=b.select('.article-list' if key=='whu' else '.noselectrow')
    if not rows:raise ValueError('No entries in journal response')
    found={}
    for r in rows:
        x=r.select_one('.article-list-title a, a.txt_biaoti, a.biaoti')
        if not x:continue
        title=text(x.get_text('',strip=True))
        raw=text(r.get_text(' ',strip=True));ref=x.get('href','').strip()
        match=re.search(r'\b10\.\d{4,9}/[A-Za-z0-9._/-]+',ref+' '+raw)
        if not match or len(title)<6:continue
        k=doi(match[0].strip(' .'))
        if not k:continue
        meta=val(r,'.article-list-time, .kmnjq, .abs_njq, .txt_njq')
        year=re.search(r'\b(20[012]\d)\b',meta or raw[len(title):])
        auth=val(r,'.article-list-author, .zuozhe, .abs_zuozhe, .authorList, .txt_zuozhe')
        authors=[a.strip()for a in re.split('[,，、;；]',auth)if a.strip()]
        journal=ISSUES[key][0]
        item=dict(id=k,kind='article',title=title,journal=journal,authors=authors,
                  sources=['期刊官网'],date=year[1]if year else '',basis='published')
        if key=='dd':
            box=r.select_one('.white_content.zhaiyao')
            ab=text(box.get_text('',strip=True),5400) if box else ''
            if len(ab)>=100 and not re.search(r'@|https?://',ab):item['_abstract']=ab
        if key=='whu' and not re.match('^10.13203/',k):continue
        if key=='whu':item['url']='https://ch.whu.edu.cn/article/doi/'+k
        else:item['url']=url.urljoin(ISSUES[key][1],ref)
        if not legal_url(item['url']) or url.urlsplit(item['url']).netloc!=url.urlsplit(ISSUES[key][1]).netloc:item.pop('url',None)
        found[k]=item
    if not found:raise ValueError('Journal markup has changed')
    return list(found.values())

def publisher_details(p,body):
    """Read the abstract and bilingual metadata only after DOI verification."""
    b=soup(body)
    def values(name):
        return [text(x.get('content'))for x in b.select('meta[name="citation_'+name+'"]')if x.get('content')]
    def first(name):
        return next(iter(values(name)),'')
    if not p.get('id') or doi(first('doi'))!=p['id']:raise ValueError('Publisher DOI mismatch')
    dates=[(valid_date(first(k).replace('/','-')),label)for k,label in
        (('online_date','online'),('publication_date','published'),('date','published'))]
    choices=sorted((date,kind)for date,kind in dates if len(date)==10 and '2010-01-01'<=date<=now().astimezone(BJ).date().isoformat())
    if choices:p.update(date=choices[0][0],basis=choices[0][1])
    if chinese(p['title']):
        titles=[t for t in values('title')if not chinese(t) and len(re.findall('[A-Za-z]',t))>=10 and len(t)<510]
        if titles:p.update(translation=titles[0],publisherTitle=True)
    box=b.select_one('#collapseOne .panel-body > p')
    if box:
        source=box.get_text('',strip=True)
        if re.match(r'^摘\s*要\s*[:：]',source):
            ab=text(source,5400)
            if len(ab)>=100 and chinese(ab) and not re.search(r'@|https?://|关键词[:：]|参考文献',ab):p['_abstract']=ab
    return p

def whu_details(p,body):
    b=soup(body)
    def attr(name):
        node=b.select_one('meta[name="citation_'+name+'"]')
        return node.get('content','')if node else ''
    identifier=b.select_one('meta[name="dc.identifier"]')
    verified=doi(attr('doi')) or (doi(identifier.get('content','')) if identifier else '')
    if verified!=p['id']:raise ValueError('No matching citation on publisher page')
    online=valid_date(attr('online_date').replace('/','-'))
    dt=online or valid_date(attr('publication_date').replace('/','-'))
    authors=[text(z.get('content'))for z in b.select('meta[name="citation_author"]')]
    if not authors:authors=[text(x)for x in re.split('[,，、;；]',attr('authors')) if text(x)]
    ab=val(b,'.abstract-cn, .article-abstract')
    if dt:p.update(date=dt,basis='online' if online else 'published')
    if authors:p.update(authors=authors)
    if ab:p['_abstract']=ab
    return p

def institutional_list(body):
    b=soup(body);items={}
    for tag in b.select('a[href*="/info/"]'):
        title=text(tag.get('title') or tag.get_text(' ',strip=True))
        href=url.urljoin(IEF,tag['href'])
        if not re.fullmatch(r'https://www\.ief\.ac\.cn/kydts/info/20\d\d/\d{4,8}\.html',href):continue
        if '地震' in title and IEF_WORDS.search(title)and not re.search('会议|培训|学术报告|招聘|论文|评审|年度|岗位|基金项目|表彰|科考组|部门|学术交流',title):
            items[href]=title
    if not b.select('a[href*="/info/"]'):raise ValueError('No institute records in response')
    return items

def institute(href,body):
    b=soup(body);el=b.select_one('meta[name="PubDate"]')
    dt=valid_date(el.get('content')) if el else ''
    title=text(b.title.get_text(strip=True).split('-中国地震局')[0])if b.title else ''
    t=val(b,'.xilan-content-main')
    if not dt or not title or not t:raise ValueError('Incomplete technical note')
    au=re.search(r'(?:撰稿人|拟稿人|撰稿|作者)[:：]\s*([^，、。()]{1,34}?)(?:审稿|审核|\(|$)',t)
    names=au[1].strip().split() if au else []
    if names and any(len(s)<2 for s in names):names=[au[1].strip()]
    t=re.split('撰稿人|拟稿人|参考文献|审核人|作者简介|通讯作者|电子邮箱|[Ee]-?[Mm]ail',t)[0].strip()
    key='ief-'+href.split('/')[-1].split('.')[0]
    p=record('机构官网',key,'report',title,names,'中国地震局地震预测研究所',dt,'issued',t[:2200],url=href)
    return p
