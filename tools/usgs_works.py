"""Public metadata from the USGS Publications Warehouse, separate from the event catalog."""
from __future__ import annotations
import re,time
from datetime import date
from fetch import now,BJ,get,write,read,CACHE
from metadata import doi,record,text,valid_date
from associate import FOCUS,EXCLUDE

BASE='https://pubs.usgs.gov/pubs-services/publication/'
DOCS='https://pubs.usgs.gov/documentation/web_service_documentation'
NAME='USGS Publications Warehouse'
TYPES={'Journal Article':'article','USGS Numbered Series':'report','USGS Unnumbered Series':'report'}

def admissible(key,title,venue):
    # The Warehouse labels individual GSA book chapters "Journal Article".
    # A DOI/Crossref chapter or whole proceedings volume must not inflate the
    # journal count, even when restoring a pre-filtered cache.
    if re.fullmatch(r'10\.1130/20\d\d\.\d+\(\d+\)',key):return False
    if re.fullmatch(r'(?i)(?:(?:GSA|Geological Society of America) Special Papers?|Special Papers? of the Geological Society of America|Field Guides?)',venue):return False
    return not re.match(r'(?i)^proceedings of\b',title)

def archived(root):
    for path in sorted((root/'harvest'/'usgs_works').glob('*.json')):
        row=read(path)
        if admissible(row['id'],row['title'],row['journal']):yield row

def warehouse(row,day):
    if not isinstance(row,dict) or row.get('publicationStatus')!='PW':return
    subclass=(row.get('publicationSubtype')or{}).get('text','')
    kind=TYPES.get(subclass)
    if not kind:return
    key=doi(row.get('doi'))
    ident=str(row.get('indexId')or'')
    if not key or not re.fullmatch(r'[a-zA-Z0-9_-]{2,65}',ident):return
    if kind=='report' and not key.startswith('10.3133/'):return
    title=text(row.get('title'))
    venue=text((row.get('seriesTitle')or{}).get('text',''))
    if not title or not venue or re.search(r'@|https?://',title+venue) or EXCLUDE.search(title):return
    if not admissible(key,title,venue):return
    if re.match(r'(?i)^(?:retract|withdraw|comment on|errat|correcti|response to|reply to)',title):return
    body=text(row.get('docAbstract'),9700)
    if re.search(r'@|https?://',body):
        body=re.sub(r'(?i)\S+@\S+|https?://\S+','',body)
    if not FOCUS.search(title+' '+body[:860]):return
    # A public posting or metadata edit is not proof of the publication date.
    # A later print year must never advance an item's ranking.
    released=valid_date(row.get('displayToPublicDate'))
    if released and released>day:return
    date=valid_date(row.get('publicationDate'))
    year=valid_date(str(row.get('publicationYear')or''))
    if not date or date>day:date=year
    if not date or date>day or date<'2000':return
    authors=[]
    for c in (row.get('contributors')or{}).get('authors',[]):
        if not isinstance(c,dict) or c.get('corporation'):continue
        # Warehouse contributor display strings often include emails and ORCIDs.
        # Only the individual name components are used.
        if not c.get('family'):continue
        a=' '.join(text(c.get(k)) for k in ('given','middleInitial','family') if c.get(k))
        if a and not re.search(r'@|https?://|\d',a):authors.append(a)
    link='https://pubs.usgs.gov/publication/'+ident
    return record(NAME,key,kind,title,authors,venue,date,'published',body,mirror=link)

def page(params,n,size=125):
    q={**params,'page_number':n,'page_size':size,'mimeType':'json'}
    a=get(BASE,q,attempts=2,timeout=28,size=11500000)
    if not isinstance(a,dict) or not isinstance(a.get('records'),list) or int(a.get('pageNumber',-1))!=n:
        raise ValueError('Invalid USGS publication response')
    total=int(a['recordCount'])
    if total<0 or len(a['records'])>size or (not a['records']and (n-1)*size<total):
        raise ValueError('Partial USGS publication response')
    return a['records'],total

def monitor(probe):
    today=now().astimezone(BJ).date()
    window=max(4,(today-date.fromisoformat(probe.start(4))).days+1)
    # New public releases first. Look for metadata changes separately.
    seen=set();size=125
    for mode,maximum in [('pub_x_days',2),('mod_x_days',4)]:
        for n in range(1,maximum+1):
            if n>1 or mode=='mod_x_days':time.sleep(2)
            rows,count=page({mode:window},n,size)
            fresh=[]
            for row in rows:
                item=warehouse(row,today.isoformat())
                if item and item['id']not in seen:
                    fresh.append(item)
                    seen.add(item['id'])
            probe.accept(fresh,len(rows))
            if (n-1)*size+len(rows)>=count:break
            if len(rows)<size:
                probe.issue('incomplete page')
                break
        else:probe.issue('page limit')

def history():
    """Optional one-time coverage check. Cache only the selected scholarly fields."""
    folder=CACHE/'harvest'/'usgs_works'
    folder.mkdir(parents=True,exist_ok=True)
    today=now().astimezone(BJ).date().isoformat()
    total_seen=set()
    for word in ('earthquake','tsunami','aftershock','coseismic'):
        size=160
        for n in range(1,46):
            meta=CACHE/'originChecks'/'usgs-pub'/f'{word}-{n}.json'
            if meta.exists():
                status=read(meta);total_seen.update(status['ids'])
                if status.get('end'):break
                continue
            time.sleep(4)
            rows,count=page(dict(q=word,startYear=2000),n,size)
            ids=[]
            for row in rows:
                item=warehouse(row,today)
                if not item:continue
                ids.append(item['id'])
                total_seen.add(item['id'])
                write(folder/(row['indexId']+'.json'),item)
            finished=(n-1)*size+len(rows)>=count
            print(word,n,count,len(ids),len(total_seen),flush=True)
            write(meta,dict(ids=ids,end=finished))
            if finished:break
            if len(rows)<size:raise ValueError('Truncated USGS archive')
if __name__=='__main__':
    import sys
    if '--history'in sys.argv:history()
