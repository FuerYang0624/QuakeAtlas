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
        if key=='whu' and not re.match('^10.13203/',k):continue
        if key=='whu':item['url']='https://ch.whu.edu.cn/article/doi/'+k
        else:item['url']=url.urljoin(ISSUES[key][1],ref)
        if not legal_url(item['url']) or url.urlsplit(item['url']).netloc!=url.urlsplit(ISSUES[key][1]).netloc:item.pop('url',None)
        found[k]=item
    if not found:raise ValueError('Journal markup has changed')
    return list(found.values())

def whu_details(p,body):
    b=soup(body)
    def attr(name):
        node=b.select_one('meta[name="citation_'+name+'"]')
        return node.get('content','')if node else ''
    identifier=b.select_one('meta[name="dc.identifier"]')
    verified=doi(attr('doi')) or (doi(identifier.get('content','')) if identifier else '')
    if verified!=p['id']:raise ValueError('No matching citation on publisher page')
    dt=valid_date(attr('online_date')) or valid_date(attr('publication_date'))
    authors=[text(z.get('content'))for z in b.select('meta[name="citation_author"]')]
    if not authors:authors=[text(x)for x in re.split('[,，、;；]',attr('authors')) if text(x)]
    ab=val(b,'.abstract-cn, .article-abstract')
    if dt:p.update(date=dt,basis='online')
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
