"""Retrieve only the public tables of contents shown by 地震研究 (ISSN 1000-0666).

Use the issue count returned by LastIssueList. The Count value printed next to
each issue in GetCatalog is an annual tally, not a per-issue total.
"""
from __future__ import annotations
import re,time
from metadata import text,chinese,valid_date,doi,record,get,now,BJ
NAME='地震研究'
HOME='https://dzyj.paperopen.com/'
LIST=HOME+'api/api/Web/'
LINK=HOME+'#/digest?ArticleID='
PREFIX=r'10\.20015/j\.cnki\.issn1000-0666\.(20\d\d)\.\d{3,6}'

# The 2022 no. 2 and no. 4 tables assign each of these DOIs to
# two different papers (1130/1168 and 1132/1167). Keep their actual
# publisher IDs and links until the conflicting assignments are resolved.
SHARED={'10.20015/j.cnki.issn1000-0666.2022.0051','10.20015/j.cnki.issn1000-0666.2022.0052'}

def issues(payload):
    data=payload.get('Data') or {}
    if not payload.get('IsSuccess') or not any(item.get('ItemName')==NAME for item in data.get('Field',())):
        raise ValueError('Not the Journal of Seismological Research catalogue')
    found={}
    for volume in data.get('Year',[]):
        year=volume['PublishYear']
        if not re.fullmatch(r'20\d\d',year) or not 2010<=int(year)<=now().astimezone(BJ).year+1:continue
        for entry in volume['Issue']:
            k=entry['IssueId']
            if type(k)!=int or k<1 or k in found:raise ValueError('Duplicate or missing issue ID')
            found[k]=(k,year,entry['IssueNum'])
    if not found:raise ValueError('Empty journal catalogue')
    return sorted(found.values(),key=lambda row:(row[1],row[2].zfill(3),row[0]),reverse=True)

def article(row):
    aid=row.get('ArticleID')
    if (type(aid)!=int or aid<=0 or not row.get('Validity') or row.get('PrePrint')):return
    year=row['PublishYear']
    raw=(row.get('DOI') or '').strip()
    k=doi(raw)
    if raw:
        matched=re.fullmatch(PREFIX,k)
        if not matched or matched[1]!=year:return
        if k in SHARED:k='dzyj-'+str(aid)
    else:k='dzyj-'+str(aid)
    day=valid_date(row.get('Publish_Date'))
    if len(day)!=10 or abs(int(day[:4])-int(year))>1:day=year
    if day>now().astimezone(BJ).date().isoformat():return
    authors=text(re.sub(r'<sup\b[^>]*>.*?</sup>','',row.get('AuthorsList') or '',flags=re.I|re.S))
    # A handful of archive issues append affiliation text to the byline
    # and use plain digits or private-use glyphs for footnotes.
    authors=authors.split('(')[0]
    names=[]
    for name in re.split('[,，、;；]',authors):
        name=re.sub(r'(?i)(?:sup>)?[\d\s*†‡\ue000-\uf8ff]+$','',name).strip()
        if re.fullmatch(r'[\u3400-\u9fff\s·]+',name):name=''.join(name.split())
        if name and not name.isdigit():names.append(name)
    if not names:
        # Two early issues put "(1." at the start of the byline. Only
        # use the full publisher citation when it explicitly lists names.
        cite=text(row.get('InCite'))
        by,stop,_=cite.partition('.')
        if stop and re.fullmatch(r'[\u3400-\u9fff]{2,6}(?:,[\u3400-\u9fff]{2,6}){1,30}',by) and '等' not in by.split(','):
            names=by.split(',')
    if not names or '@' in authors or any(len(a)>90 for a in names):return
    ab=text(row.get('Abstract_Chinese'),8000)
    if not chinese(ab) or re.search(r'@|https?://|参考文献',ab):ab=''
    en=text(row.get('TitleE'),850,title=True)
    if (len(en)<12 or '@' in en or re.search('https?://',en,re.I) or chinese(en)):en=''
    title=text(row.get('Title'),850,title=True).rstrip(' *')
    title=re.sub(r'(?<=\d)\.\s+(?=\d)', '.',title)
    en=en.rstrip(' *')
    return record('期刊官网',k,'article',title,names,NAME,day,'published',ab,
                  url=LINK+str(aid),translation=en,publisherTitle=bool(en))

def parse(payload,issue):
    key,year,number=issue
    rows=payload.get('Data') or []
    if (not payload.get('IsSuccess') or not rows or len(rows)!=payload.get('ItemCount')
            or len(rows)>=100 or len({r['ArticleID'] for r in rows})!=len(rows)):
        raise ValueError('Incomplete issue')
    if any(r.get('IssueID')!=key or r.get('PublishYear')!=year or r.get('IssueNum')!=number for r in rows):
        raise ValueError('Unexpected issue')
    papers=[p for r in rows if (p:=article(r))]
    if not papers or len(set(p['id'] for p in papers))!=len(papers):raise ValueError('Incorrect number of articles')
    return papers

def monitor(probe,deep,known=None):
    catalogue=issues(get(LIST+'GetCatalog',timeout=42,attempts=3))
    def read_issue(issue):
        time.sleep(3.5)
        raw=get(LIST+'LastIssueList',dict(PageSize=100,IssueId=issue[0]),timeout=35,attempts=2)
        previous=known or {}
        batch=parse(raw,issue)
        for p in batch:
            old=previous.get(p['id'],{})
            if (old.get('url','').startswith(LINK) and old['url']!=p['url'] and old.get('title')!=p['title']):
                p['id']='dzyj-'+p['url'][len(LINK):]
                probe.issue('Conflicting journal DOI')
        probe.accept(batch,len(raw['Data']))
    read_issue(catalogue[0])
    if deep:
        for issue in probe.batches(catalogue[1:],1,lambda r:r[0]):read_issue(issue)

def receipt(catalogue,pages):
    """Public per-issue totals for one private replay. Never include abstracts."""
    result=[];seen=set()
    for issue in issues(catalogue):
        raw=pages[issue[0]]
        articles=parse(raw,issue)
        ids={r['ArticleID'] for r in raw['Data']}
        if ids & seen:raise ValueError('Duplicate publisher article between issues')
        seen.update(ids)
        result.append(dict(year=issue[1],issue=issue[2],issueId=issue[0],
                           rows=len(ids),metadata=len(articles),
                           doi=sum(bool(doi(p['id'])) for p in articles)))
    return dict(journal=NAME,source=HOME,issues=result,rows=len(seen))

def inventory(data):
    rows=data['issues']
    if not rows or data['source']!=HOME or data['journal']!=NAME:raise ValueError('Unexpected journal')
    if len({r['issueId'] for r in rows})!=len(rows) or data['rows']!=sum(r['rows'] for r in rows):
        raise ValueError('Inconsistent publisher tallies')
    if not all(0<=r['doi']<=r['metadata']<=r['rows']<100 and re.fullmatch(r'20\d\d',r['year']) for r in rows):
        raise ValueError('Invalid issue count')
    return dict(start=min(r['year']for r in rows),finish=max(r['year']for r in rows),
                issues=len(rows),records=data['rows'])

if __name__=='__main__':
    from fetch import read,write,CACHE,CONFIG
    import json
    path=CACHE/'dzyj'
    catalog=get(LIST+'GetCatalog')
    pages={}
    for key,year,number in issues(catalog):
        file=path/f'issue-{key}.json'
        data=read(file)
        if not data:
            time.sleep(4)
            data=get(LIST+'LastIssueList',dict(PageSize=100,IssueId=key))
            parse(data,(key,year,number))
            write(file,data)
        pages[key]=data
    data=receipt(catalog,pages)
    print(inventory(data))
    write(CONFIG/'dzyj-issues.json',json.dumps(data,ensure_ascii=False,indent=2))
