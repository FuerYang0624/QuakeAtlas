"""Publisher-first checks for EGUsphere and recent journal issues.

The feeds include both discussion papers and final articles. A discussion page is
never treated as proof of peer review. Do not infer a version link from widgets.
"""
from __future__ import annotations
import hashlib
import re
import time
from datetime import datetime
from bs4 import BeautifulSoup
from fetch import get,RateLimited,now,BJ
from metadata import doi,text,valid_date,record,PREPRINTS
from associate import FOCUS,EXCLUDE

JOURNALS={'se':'Solid Earth','nhess':'Natural Hazards and Earth System Sciences',
          'essd':'Earth System Science Data','os':'Ocean Science'}
LISTS={name:'https://'+name+'.copernicus.org/'for name in ['egusphere',*JOURNALS]}
PAUSE=2.8
TITLE=re.compile(r'(?:10\.5194/)?(egusphere|se|nhess|essd|os)-(?:(\d{1,3})-(\d{1,7})-(20\d\d)|(20\d\d)-(\d{1,7}))')
MIRROR=re.compile(r'https://egusphere\.copernicus\.org/preprints/(20\d\d)/(egusphere-\1-\d{1,7})/')
MONTH='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()

def address(identifier):
    """Only fetch a URL generated from an exact, recognised article DOI."""
    m=TITLE.fullmatch(identifier)
    if not m:raise ValueError('Unrecognised Copernicus identifier')
    name=m[1]
    if m[2]:
        if name not in JOURNALS:raise ValueError('Unsupported journal')
        return LISTS[name]+f'articles/{m[2]}/{m[3]}/{m[4]}/'
    folder=m[5]+'/' if name=='egusphere' else ''
    return LISTS[name]+'preprints/'+folder+identifier.split('/')[-1]+'/'

def listing(raw,channel):
    page=BeautifulSoup(raw,'html.parser')
    cards=page.select('.paperlist-object')
    if not cards:raise ValueError('Missing publication list')
    entries={}
    for item in cards:
        a=item.select_one('a.article-title[href]')
        ref=item.select_one('.citation')
        when=item.select_one('.published-date')
        if not a or not ref or not when:raise ValueError('Incomplete recent publication')
        title=text(a.get_text(' ',strip=True))
        short=item.select_one('.short_summary .content')
        summary=text(short.get_text(' ',strip=True))if short else ''
        if not FOCUS.search(title+' '+summary) or EXCLUDE.search(title):continue
        citation=ref.get_text(' ',strip=True)
        keys={doi(x.rstrip('.,;'))for x in re.findall(r'https://doi\.org/([^\s,]+)',citation,re.I)}
        if len(keys)!=1 or ''in keys:raise ValueError('Ambiguous article identifier')
        key=keys.pop()
        external=''
        if citation.lower().startswith('external preprint server'):
            mirror=MIRROR.fullmatch(a['href'])
            if not mirror:raise ValueError('Invalid discussion URL')
            if not any(key.startswith(k)for k in PREPRINTS):continue
            external=key
            key=mirror[2]
        if address(key)!=a['href'] or TITLE.fullmatch(key)[1] not in (channel,'egusphere'):
            raise ValueError('Wrong journal or record URL')
        day,month,year=when.get_text(' ',strip=True).split()
        date=datetime(int(year),MONTH.index(month)+1,int(day)).date().isoformat()
        signature=hashlib.sha256((title+'\n'+date+'\n'+external).encode()).hexdigest()[:16]
        entries[key]={'date':date,'signature':signature}
        if external:entries[key]['external']=external
    return entries,len(cards)

def detail(key,raw,external=''):
    page=BeautifulSoup(raw,'html.parser')
    def values(name):
        return [text(el.get('content'))for el in page.select('meta[name="citation_'+name+'"]')if el.get('content')]
    def first(name):return next(iter(values(name)),'')
    location=address(key)
    match=TITLE.fullmatch(key)
    journal=JOURNALS[match[1]] if match[2] else ('EGUsphere' if match[1]=='egusphere' else JOURNALS[match[1]]+' Discussions')
    if not external and not doi(key):raise ValueError('Missing DOI')
    if external and (match[1]!='egusphere' or not any(external.startswith(k) for k in PREPRINTS)):
        raise ValueError('Unexpected external discussion')
    if first('journal_title')!=journal or doi(first('doi'))!=(external or key):
        raise ValueError('Inconsistent publisher metadata')
    byline=values('author')
    title=first('title')
    day=valid_date(first('publication_date').replace('/','-'))
    if len(day)!=10 or not title or not byline:raise ValueError('Missing article metadata')
    description=re.sub(r'^Abstract[.:]\s*','',first('abstract'),flags=re.I)
    if re.search(r'^(?:withdrawn|retracted|erratum|corrigendum)\b',title,re.I):return None
    if external:
        # The discussion opening date may be far later than original posting.
        return record('EGUsphere',external,'preprint',title,byline,'EGUsphere',now().astimezone(BJ).date().isoformat(),
                      'seen',description,url=location)
    row=record('Copernicus',key,'article'if match[2]else'preprint',
        title,byline,journal,day,'online'if match[2]else'posted',description,url=location)
    if row:row['journal']=journal
    return row

def monitor(probe,old,limit=None):
    """Use only the short text to preselect entries, never to create a reading note."""
    if limit is None:limit=14 if old.get('seen') else 28
    seen=dict(old.get('seen',{}))
    pending={k:dict(v)for k,v in old.get('pending',{}).items()}
    stopped=False
    for index,(channel,source)in enumerate(LISTS.items()):
        if index:time.sleep(PAUSE)
        try:
            refs,total=listing(get(source,text=True,timeout=17,attempts=1,size=4800000),channel)
            probe.accept([],total)
            for k,v in refs.items():
                if v['signature']==seen.get(k):pending.pop(k,None)
                elif v['signature']!=pending.get(k,{}).get('signature'):pending[k]=v
        except Exception as exc:
            probe.issue(exc)
            if isinstance(exc,RateLimited):
                stopped=True;break
    if not stopped:
        order=sorted(pending,key=lambda k:(-pending[k].get('attempt',0),pending[k]['date'],k),reverse=True)
        errors=0
        for key in order[:limit]:
            try:
                time.sleep(PAUSE)
                row=detail(key,get(address(key),text=True,timeout=18,attempts=1,size=6500000),pending[key].get('external',''))
                probe.accept([row] if row else [],0)
                seen.pop(key,None)
                seen[key]=pending.pop(key)['signature']
                errors=0
            except Exception as exc:
                probe.issue(exc)
                if isinstance(exc,RateLimited):break
                errors+=1
                pending[key]['attempt']=pending[key].get('attempt',0)+1
                if errors>=2:break
    if pending and not probe.problems:probe.issue('pending records')
    return {'seen':dict(list(seen.items())[-900:]),'pending':pending}
