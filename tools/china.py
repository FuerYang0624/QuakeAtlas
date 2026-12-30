"""Opt-in public tables of contents and published technical bulletins, no login or full texts."""
from __future__ import annotations
from bs4 import BeautifulSoup
from metadata import *

HEP={'hep':('地震工程学报','1000-0844',r'10\.20000/j\.1000-0844\.20\d{9}'),
     'wee':('世界地震工程','1007-6069',r'10\.19994/j\.cnki\.wee\.20\d\d\.\d{4}')}
CAST={'castpg':('地球物理学进展','dqwlxjz',r'10\.6038/pg(20\d\d)[a-z0-9]{4,10}'),
      'castch':('测绘学报','chxb',r'10\.11947/j\.agcs\.(20\d\d)\.\d{6,12}')}
CAST_BASE='https://castjournals.cast.org.cn/joweb/'
ISSUES={**{k:(name,CAST_BASE+slug+'/CN/current')for k,(name,slug,_)in CAST.items()},
        **{k:(name,f'https://cjournal.hep.com.cn/{issn}/CN/current')for k,(name,issn,_)in HEP.items()},
        'zg':('中国地震','https://zgdz.ijournals.cn/'),
        'nldz':('内陆地震','https://nldz.magtechjournal.com/CN/current'),
        'whu':('武汉大学学报（信息科学版）','https://ch.whu.edu.cn/cn/article/latest'),
        'dd':('地震地质','https://www.dzdz.ac.cn/CN/0253-4967/current.shtml'),
        'dz':('地震','https://dizhen.ief.ac.cn/CN/1000-3274/current.shtml')}
IEF='https://www.ief.ac.cn/kydts/index.html'
IEF_WORDS=re.compile('震源|同震|破裂|孕震|波场|震后形变|应力|滑动分布|蕴震|速率场|变率场|应变率|地震.{0,9}模型|发震构造|震害特征|震源机制|余震序列|遥感解译|震害解译|海啸模拟|潜在断裂|构造解析')
def soup(body):return BeautifulSoup(body,'html.parser')
def val(node,sel):
    elem=node.select_one(sel)
    return text(elem.get_text(' ',strip=True)) if elem else ''
def china_earthquakes(b):
    """Public issued tables have Chinese abstracts and stable, publisher-issued article numbers."""
    entries={}
    for r in b.select('.article_line, .slideTxtBox_list_right'):
        a=r.select_one('.article_title a, .slideTxtBox_list_title a')
        if not a:continue
        path=a.get('href','').strip()
        match=re.fullmatch(r'/?zgdz/article/abstract/(20[1-3]\d\d{4,7}|zgdzzwb-\d{2}-\d-\d{1,4})',path)
        if not match:continue  # omit the homepage's unrelated most-read/bibliography panel
        ident=match[1]
        namespace=val(r,'.article_position,.slideTxtBox_list_time')
        year=re.match(r'^(20[1-3]\d)\b',namespace)
        year=year[1] if year else ident[:4]
        if not year.isdigit():continue
        title=text(a.get_text('',strip=True))
        authors=[x.strip() for x in re.split('[,，;；、]',val(r,'.article_author, .slideTxtBox_list_author')) if x.strip()]
        if not authors or re.search(r'目录|会议通知|征稿|稿约|编者按|封[面底]|编委会|补正|更正|纪念|^前言|讣告|致读者|审稿专家|^序言',title):continue
        src=r.select_one('.abstract_body, .bb_1')
        body=text(src.get_text('',strip=True),6800) if src else ''
        if not chinese(body) or re.search(r'@|https?://|参考文献',body):body=''
        link=ISSUES['zg'][1]+path.lstrip('/')
        p=record('期刊官网','zgdz-'+ident,'article',title,authors,ISSUES['zg'][0],year,'published',body,url=link)
        if p:entries[p['id']]=p
    if not entries:raise ValueError('No indexed articles on the issue page')
    return list(entries.values())

def zg_details(p,body):
    b=soup(body)
    def values(key):return [text(x.get('content')) for x in b.select('meta[name="citation_'+key+'"]') if x.get('content')]
    names=values('title');refs=values('abstract_html_url')
    if '中国地震' not in values('journal_title') or not p['id'].startswith('zgdz-') or not refs or url.urlsplit(refs[0]).path.rstrip('/').split('/')[-1]!=p['id'][5:]:
        raise ValueError('Unmatched publisher ID')
    if not any(fold(t)==fold(p['title']) for t in names):raise ValueError('Article title changed')
    translations=[t for t in names if not chinese(t) and len(re.findall('[A-Za-z]',t))>=10 and len(t)<510]
    if translations:p.update(translation=translations[0],publisherTitle=True)
    when=val(b,'.his')
    dates=[]
    for label,t in re.findall(r'(在线发布日期|出版日期)\s*[:：]?\s*(20\d{2}-\d\d-\d\d)',when):
        if valid_date(t) and '2010-01-01'<=t<=now().astimezone(BJ).date().isoformat():
            dates.append((t,'online' if label=='在线发布日期' else 'published'))
    if dates:p['date'],p['basis']=min(dates)
    return p

def cast_issue(doc,key):
    """CAST publishes DOI, issue citation and abstract together. Keep each card isolated."""
    journal,slug,pattern=CAST[key]
    prefix=CAST_BASE+slug+'/CN/'
    articles={}
    for card in doc.select('.article-list li .article-l'):
        a=card.select_one('.j-title-1 a[href]')
        if not a:continue
        dest=url.urljoin(prefix,a.get('href','').strip())
        if not re.fullmatch(re.escape(prefix)+r'\d{16,20}',dest):continue
        info=val(card,'.j-volumn-doi')
        citation=re.match(re.escape(journal)+r'\s*\.?\s*(20\d\d)\s*,\s*\d+\s*\(',info)
        ids=re.findall(r'\bdoi\s*:\s*(10\.\d{4,9}/[a-z0-9._/-]+)',info,re.I)
        if not citation or len(ids)!=1:continue
        k=doi(ids[0].rstrip('.'))
        check=re.fullmatch(pattern,k)
        if not check or check[1]!=citation[1]:continue
        title=text(a.get_text('',strip=True),850,title=True)
        authors=[s.strip() for s in re.split('[,，、;；]',val(card,'.j-author')) if s.strip()]
        if not authors or any('@' in s or len(s)>140 for s in authors):continue
        ab=val(card,'.j-abstract')
        if len(ab)<100 or not chinese(ab) or re.search(r'@|https?://|关键词[:：]|参考文献',ab):ab=''
        p=record('期刊官网',k,'article',title,authors,journal,citation[1],'published',ab,url=dest)
        if p:
            if k in articles and (articles[k]['title']!=p['title'] or articles[k]['url']!=dest):
                raise ValueError('Ambiguous CAST journal DOI')
            articles[k]=p
    if not articles:raise ValueError('Unrecognized CAST issue')
    return list(articles.values())

def toc(body,key):
    b=soup(body)
    if key in CAST:return cast_issue(b,key)
    if key=='zg':return china_earthquakes(b)
    rows=b.select('.article-list' if key=='whu' else '.noselectrow')
    if not rows:raise ValueError('No entries in journal response')
    found={}
    for r in rows:
        x=r.select_one('.article-list-title a, a.txt_biaoti, a.biaoti, .j-title-1 a[href]')
        if not x:continue
        title=text(x.get_text('',strip=True))
        raw=text(r.get_text(' ',strip=True));ref=x.get('href','').strip()
        match=re.search(r'\b10\.\d{4,9}/[A-Za-z0-9._/-]+',ref+' '+raw)
        if not match or len(title)<6:continue
        k=doi(match[0].strip(' .'))
        if not k:continue
        meta=val(r,'.article-list-time, .kmnjq, .abs_njq, .txt_njq, .j-volumn')
        year=re.search(r'\b(20[012]\d)\b',meta or raw[len(title):])
        auth=val(r,'.article-list-author, .zuozhe, .abs_zuozhe, .authorList, .txt_zuozhe, .j-author')
        authors=[a.strip()for a in re.split('[,，、;；]',auth)if a.strip()]
        journal=ISSUES[key][0]
        item=dict(id=k,kind='article',title=title,journal=journal,authors=authors,
                  sources=['期刊官网'],date=year[1]if year else '',basis='published')
        if key in HEP:
            # The year inside this DOI can be submission, not publication.
            if not re.fullmatch(HEP[key][2],k) or not year:continue
            if doi(val(r,'.j-doi'))!=k:continue
            full=url.urljoin(ISSUES[key][1],ref)
            if full.casefold()!=url.urljoin(ISSUES[key][1],k).casefold():continue
            if int(year[1])>now().astimezone(BJ).year:
                item.update(date=now().astimezone(BJ).date().isoformat(),basis='seen')
        if key=='nldz':
            if not re.fullmatch(r'10\.16256/j\.issn\.1001-8956\.20\d\d\.\d{2}\.\d{3}',k):continue
            if url.urljoin(ISSUES[key][1],ref)!='https://nldz.magtechjournal.com/CN/'+k:continue
            if doi(val(r,'.j-doi'))!=k or not year or k.split('.')[-3]!=year[1]:continue
            ab=text(val(r,'.j-abstract'),5400)
            if len(ab)>=100 and chinese(ab) and not re.search(r'@|https?://|关键词[:：]|参考文献',ab):item['_abstract']=ab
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

def hep_authors(auth):
    # Older deposits use a single comma-separated value, including full-width
    # separators. Never split an English "Last, First" name on its comma.
    names=[]
    for a in auth:
        parts=[v.strip()for v in re.split(r'[,，、;；]',a)if v.strip()]
        if parts and all(re.search(r'[\u3400-\u9fff]',v)for v in parts):names.extend(parts)
        elif a.strip():names.append(a.strip())
    return names

def publisher_details(p,body):
    """Read the abstract and bilingual metadata only after DOI verification."""
    b=soup(body)
    def values(name):
        return [text(x.get('content'))for x in b.select('meta[name="citation_'+name+'"]')if x.get('content')]
    def first(name):
        return next(iter(values(name)),'')
    if not p.get('id') or doi(first('doi'))!=p['id']:raise ValueError('Publisher DOI mismatch')
    hep=next((title for title,issn,pattern in HEP.values() if re.fullmatch(pattern,p['id'])),None)
    if hep:
        if first('journal_title')!=hep or fold(first('title'))!=fold(p['title']):raise ValueError('Journal title or article mismatch')
        auth=hep_authors(values('author')) or hep_authors([val(b,'p.yicangdsjk_div_left_authe')])
        if auth and all(0<len(a)<=90 and not re.search(r'@|https?://',a)for a in auth):
            p['authors']=auth
        ab=text(first('abstract'),5400)
        if len(ab)>=100 and chinese(ab) and not re.search(r'@|https?://|关键词[:：]|参考文献',ab):p['_abstract']=ab
    dates=[(valid_date(first(k).replace('/','-')),label)for k,label in
        (('online_date','online'),('publication_date','published'),('date','published'))]
    choices=sorted((date,kind)for date,kind in dates if len(date)==10 and '2010-01-01'<=date<=now().astimezone(BJ).date().isoformat())
    if choices:p.update(date=choices[0][0],basis=choices[0][1])
    if chinese(p['title']):
        titles=[t for t in values('title')if not chinese(t) and len(re.findall('[A-Za-z]',t))>=10 and len(t)<510]
        if hep or p['id'].startswith('10.16256/j.issn.1001-8956.'):
            pair=[text(n.get_text('',strip=False)) for n in b.select('p.main_content_top_title')]
            if len(pair)==2 and fold(pair[0])==fold(p['title']) and not chinese(pair[1]) and 16<=len(pair[1])<=510 and not re.search('@|https?://',pair[1]):
                titles.append(pair[1])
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

IEM_NAME='中国地震局工程力学研究所'
IEM_HOME='https://www.iem.ac.cn/zxgl/zhxw'
IEM_NOTE=re.compile(r'强震动数据|地震动(?:参数|模拟|特征|时程)|地震波场|震源(?:机制|参数|反演)|破裂(?:方向|过程|模型)|液化风险|地震烈度|断层反演|同震(?:位移|形变)|震后(?:位移|形变)|余震(?:精定位|序列|分布)|海啸模拟')
def iem_records(body):
    b=soup(body);links={};seen=False
    for tag in b.select('a[href*="info?id="]'):
        href=url.urljoin(IEM_HOME,tag['href'])
        ok=re.fullmatch(r'https://(?:www\.)?(?:iem\.ac\.cn|iem\.net\.cn)/zxgl/info\?id=(\d{2,9})',href)
        if not ok:continue
        seen=True
        title=text(tag.get_text(' ',strip=True),230)
        if '地震' in title and IEM_NOTE.search(title) and not re.search('招聘|项目评审|讲座|慰问|学术会议|派员|培训',title):
            links['iem-'+ok[1]]='https://www.iem.ac.cn/zxgl/info?id='+ok[1]
    if not seen:raise ValueError('Unexpected IEM contents')
    return links

def iem_note(href,body):
    ok=re.fullmatch(r'https://www\.iem\.ac\.cn/zxgl/info\?id=(\d{2,9})',href)
    if not ok:raise ValueError('Unexpected IEM link')
    b=soup(body)
    title=text(b.title.get_text(strip=True).split(IEM_NAME)[0],300).strip(' -')if b.title else ''
    published=re.search(r'发布时间[:：]\s*(20\d\d-\d\d-\d\d)',b.get_text(' ',strip=True))
    if not published or not title or '地震'not in title or not IEM_NOTE.search(title):raise ValueError('Invalid IEM details')
    body=val(b,'.format_cont')
    excerpt=re.split(r'联系|技术咨询|数据获取|参考文献|电子邮箱|邮箱|[Ee]-?[Mm]ail|供稿|审核',body)[0]
    excerpt=re.sub(r'https?://[^\s)）]+|[^\s]+@[^\s]+',' ',excerpt)
    team=re.search(r'(强震动观测中心|地震预警技术与实时地震减灾科技创新团队|工程地震研究中心)',excerpt)
    return record('机构官网','iem-'+ok[1],'report',title,[team[1] if team else IEM_NAME],IEM_NAME,published[1],'issued',excerpt[:2100],url=href)
