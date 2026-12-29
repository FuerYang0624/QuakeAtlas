"""First-party EarthArXiv records. Only metadata and public listing pages are read."""
from __future__ import annotations
import re,time
from collections import deque
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin
from xml.etree import ElementTree as ET
from bs4 import BeautifulSoup
from metadata import doi,record,text,valid_date
from fetch import CACHE,now,get,RateLimited,write,read,UTC

HOME='https://eartharxiv.org/'
FEED=HOME+'rss/preprints/'
TOPICS={20:'Geophysics and Seismology',43:'Tectonics and Structure',27:'Oceanography',87:'Remote Sensing'}
ARTICLE=re.compile(r'https://eartharxiv\.org/repository/view/([1-9]\d{0,8})/')
DOI=re.compile(r'10\.31223/(?:osf\.io/)?[a-z0-9]+',re.I)
PAUSE=3.8

def link(number):
    address=HOME+'repository/view/'+str(number)+'/'
    if not ARTICLE.fullmatch(address):raise ValueError('Invalid preprint key')
    return address

def tree(raw):
    if re.search(r'<!DOCTYPE|<!ENTITY',raw,re.I):raise ValueError('Unexpected XML')
    return ET.fromstring(raw)

def feed(raw):
    header=tree(raw)
    if header.tag!='rss':raise ValueError('Expected RSS')
    refs={}
    for item in header.findall('channel/item'):
        m=ARTICLE.fullmatch((item.findtext('link')or'').strip())
        if not m:continue
        d=parsedate_to_datetime(item.findtext('pubDate')).astimezone(UTC).date()
        refs[m[1]]=d.isoformat()
    if not refs:raise ValueError('No EarthArXiv records in feed')
    return refs

def sitemap(raw):
    refs={}
    for item in tree(raw).findall('{*}url'):
        m=ARTICLE.fullmatch((item.findtext('{*}loc')or'').strip())
        day=valid_date(item.findtext('{*}lastmod'))
        if m and len(day)==10:refs[m[1]]=day
    if not refs:raise ValueError('No dated subject entries')
    return refs

def detail(ident,raw):
    page=BeautifulSoup(raw,'html.parser')
    def vals(k):return [text(x.get('content','')) for x in page.select('meta[name="'+k+'"]') if x.get('content')]
    def first(k):return next(iter(vals(k)),'')
    addr=link(ident)
    if first('DC.Identifier.URI')!=addr or first('DC.Publisher').lower()!='eartharxiv':
        raise ValueError('Repository identity mismatch')
    heading=next((tag for tag in page.select('h2')if tag.get_text(strip=True).upper()=='DOI'),None)
    tag=heading.find_next_sibling('p') if heading else None
    identifier=doi(tag.get_text(strip=True))if tag else ''
    if not DOI.fullmatch(identifier):raise ValueError('Missing repository DOI')
    title=first('citation_title')
    summary=first('citation_abstract')or first('DC.Description')
    day=valid_date(first('citation_publication_date') or first('DC.Date.issued'))
    language=page.get_text(' ',strip=True)
    notice_text=' '.join(el.get_text(' ',strip=True)for el in page.select('p.preprint-text,.withdrawn,.retracted,.alert'))
    if re.search(r'\bthis preprint has been (?:formally )?(?:withdrawn|retracted)\b',notice_text,re.I):
        return None,{identifier:{'source':'EarthArXiv'}}
    revision=re.search(r'This is version (\d{1,4}) of this preprint\b',language,re.I)
    names=vals('citation_author')or vals('DC.Creator')
    if not names or len(day)!=10 or not title:raise ValueError('Incomplete official metadata')
    # Only follow an explicit relation supplied by the repository. Never use
    # a DOI mentioned in an abstract, references, data or supplementary files.
    related=[]
    for notice in page.select('p.preprint-text'):
        if re.search(r'the published version of this preprint is available',notice.get_text(' ',strip=True),re.I):
            for a in notice.select('a[href^="https://doi.org/"]'):
                dest=doi(a['href'])
                if dest and dest!=identifier and dest==doi(a.get_text(strip=True)):related.append(dest)
    p=record('EarthArXiv',identifier,'preprint',title,names,'EarthArXiv',day,'posted',summary,
             rel=related,url=addr,updated=valid_date(first('DC.Date.modified')),revision=int(revision[1])if revision else None)
    return p,{}

def combine(queue,seen,refs,after=''):
    for k,stamp in refs.items():
        if stamp>=after and stamp>max(queue.get(k,''),seen.get(k,'')):
            queue[k]=stamp

def inspection_order(pending,retry,limit):
    """Prioritize new arrivals but allow delayed and failed lookups to catch up."""
    if limit<=0:return []
    date_key=lambda k:(pending[k],int(k))
    fresh=deque(sorted((k for k in pending if k not in retry),key=date_key,reverse=True))
    failed=deque(sorted((k for k in pending if k in retry),key=lambda k:(retry[k],*date_key(k))))
    batch=[]
    for n in range(min(len(pending),limit)):
        # A retry or a large arrival batch must not starve the other queue.
        if not fresh or (failed and n%6==3):key=failed.popleft()
        elif n%6==5:key=fresh.pop()
        else:key=fresh.popleft()
        batch.append(key)
    return batch

def monitor(probe,old,deep,limit=18):
    """Each observation survives processing limits. Retry partial records on a later pass."""
    pending=dict(old.get('pending',{}))
    seen=dict(old.get('seen',{}))
    stopped=False
    try:
        latest=feed(get(FEED,text=True,timeout=16,attempts=2,size=2000000))
        combine(pending,seen,latest)
        probe.accept([],0)
    except Exception as exc:
        probe.issue(exc);stopped=isinstance(exc,RateLimited)
    if deep and not stopped:
        for subject in TOPICS:
            try:
                time.sleep(PAUSE)
                data=sitemap(get(HOME+'subject/'+str(subject)+'_sitemap.xml',text=True,timeout=20,attempts=1,size=4000000))
                combine(pending,seen,data,probe.start(6))
                probe.accept([],0)
            except Exception as exc:
                probe.issue(exc)
                if isinstance(exc,RateLimited):stopped=True;break
    # A broken item should never keep younger or older submissions out.
    retry={k:int(n) for k,n in old.get('retry',{}).items() if k in pending and old.get('pending',{}).get(k)==pending[k]}
    ordered=inspection_order(pending,retry,limit)
    deadline=time.monotonic()+105
    failures=0
    if not stopped:
        for key in ordered:
            if time.monotonic()+PAUSE>=deadline:
                probe.issue('transfer budget');break
            time.sleep(PAUSE)
            try:
                row,notices=detail(key,get(link(key),text=True,timeout=16,attempts=1,size=1600000))
                probe.notices.update(notices)
                probe.accept([row] if row else [])
                seen[key]=pending.pop(key)
                failures=0
            except Exception as exc:
                probe.issue(exc);failures+=1
                if isinstance(exc,RateLimited):break
                retry[key]=retry.get(key,0)+1
                if failures>=2:break
    if pending and not probe.problems:probe.issue('pending records')
    keep=sorted(seen,key=lambda k:(seen[k],int(k)),reverse=True)[:700]
    return {'seen':{k:seen[k]for k in keep},'pending':pending,'retry':{k:n for k,n in retry.items()if k in pending}}

def listing(raw):
    b=BeautifulSoup(raw,'html.parser')
    items={}
    for a in b.select('.listing-title a[href]'):
        number=ARTICLE.fullmatch(urljoin(HOME,a['href']))
        if not number:continue
        card=a.find_parent(class_='card-content')
        title=text(a.get_text(' ',strip=True))
        excerpt=next((x.get_text(' ',strip=True)for x in card.find_all('p',recursive=False)if not x.get('class')),'')
        items[number[1]]=(title,text(excerpt,550))
    if not items:raise ValueError('Invalid EarthArXiv subject listing')
    return items


def harvest(subject,pages,delay=4.5):
    """One subject at a time. Archive titles first and limit detail reads to plausible studies."""
    from associate import FOCUS,EXCLUDE
    out=CACHE/'harvest'/'eartharxiv'
    listings=CACHE/'early'/'lists'
    candidates={}
    for n in range(1,pages+1):
        path=listings/f'{subject}-{n}.json'
        if path.exists():items=read(path)
        else:
            time.sleep(delay)
            raw=get(HOME+'repository/list/'+str(subject)+'/',{'page':n},text=True,timeout=24,attempts=2,size=4000000)
            items=listing(raw)
            write(path,items)
        for key,(title,body) in items.items():
            if FOCUS.search(title+' '+body) and not EXCLUDE.search(title):
                candidates[key]=title
        if n%5==0:print('Pages',subject,n,'candidates',len(candidates),flush=True)
        if len(items)<15:break
    skipped=0
    for key in candidates:
        f=out/(key+'.json')
        if f.exists():continue
        time.sleep(delay)
        try:
            p,notices=detail(key,get(link(key),text=True,timeout=21,attempts=1,size=2000000))
            if p:write(f,p)
            skipped=0
        except RateLimited:raise
        except (OSError,ValueError)as exc:
            skipped+=1
            print('detail skipped',subject,key,type(exc).__name__,getattr(exc,'code',''),flush=True)
            if skipped>=3:raise
    print('Completed',subject,len(candidates),flush=True)

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('subjects',nargs='+',type=int,choices=TOPICS)
    parser.add_argument('--pages',type=int,default=75)
    parser.add_argument('--delay',type=float,default=4.5)
    args=parser.parse_args()
    if not 1<=args.pages<=150 or args.delay<3.5:parser.error('Use 1 to 150 pages and at least 3.5 s apart.')
    for key in args.subjects:harvest(key,args.pages,args.delay)
