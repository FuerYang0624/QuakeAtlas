"""Auditable public Crossref backfill. Scratch files stay outside the site/repository.
Use this to recheck a specific historic term or fill gaps in an earlier result set.
"""
from __future__ import annotations
from update import CR, FIELDS
from library import *
import argparse
from datetime import date

def intervals(year,step=3):
    for m in range(1,13,step):
        first=date(year,m,1)
        after=date(year,m+step,1) if m+step<=12 else date(year+1,1,1)
        yield first,after-timedelta(days=1)

def scan(term,start,end,kind='journal-article',max_pages=10,delay=3.5):
    folder=CACHE/'harvest'/'cr'
    folder.mkdir(exist_ok=True,parents=True)
    filter_=f'from-pub-date:{start},until-pub-date:{end},type:{kind}'
    if term.startswith('10.') and '/'not in term:filter_+=',prefix:'+term
    ident=hashlib.sha256((term+'|'+filter_).encode()).hexdigest()[:24]
    base=folder/('window-'+ident)
    state=base.with_suffix('.ok')
    if state.exists() and base.with_suffix('.gz').exists():return read(state)
    cursor='*';seen=set();kept={};total=0;full=False;received=0
    for page in range(max_pages):
        time.sleep(max(2,delay))
        params={'rows':450,'cursor':cursor,'select':FIELDS,'filter':filter_}
        if not term.startswith('10.'):params['query.title']=term
        response=get(CR,params,timeout=48,attempts=2)['message']
        items=response['items']
        total=int(response['total-results'])
        before=len(seen);received+=len(items)
        for row in items:
            key=doi(row.get('DOI'))
            if not key or key in seen:continue
            seen.add(key)
            title=text(row.get('title'),760);abstract=text(row.get('abstract'),1300)
            if FOCUS.search(title+' '+abstract) and not EXCLUDE.search(title):kept[key]=row
        if len(seen)>=total or not items or len(seen)==before or not response.get('next-cursor'):
            full=len(seen)>=total
            break
        cursor=response['next-cursor']
    fields=dict(query=term,filters=filter_,time=iso(now()),total=total,received=received,distinct=len(seen),stored=len(kept),complete=full)
    path=base.with_suffix('.gz')
    tmp=base.with_suffix('.tmp')
    tmp.write_bytes(gzip.compress(pack(list(kept.values())).encode(),compresslevel=2))
    # Do not replace a more complete harvest by a failed transfer.
    if not path.exists() or len(kept)>=len(json.loads(gzip.decompress(path.read_bytes()))):tmp.replace(path)
    else:tmp.unlink()
    write(state if full else base.with_suffix('.partial'),fields)
    print(term,start,end,'total',total,'read',len(seen),'selected',len(kept),flush=True)
    return fields

def run():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('terms',nargs='+')
    parser.add_argument('--start',type=int,default=now().year)
    parser.add_argument('--end',type=int,default=now().year)
    parser.add_argument('--step',type=int,choices=(1,2,3,4,6,12),default=3)
    parser.add_argument('--kind',choices=('journal-article','posted-content','proceedings-article'),default='journal-article')
    args=parser.parse_args()
    if not 2010<=args.start<=args.end<=now().year+1:parser.error('choose years between 2010 and the next publication year')
    incomplete=0
    for term in args.terms:
        for year in range(args.end,args.start-1,-1):
            for start,end in intervals(year,args.step):
                status=scan(term,start,end,args.kind)
                if not status['complete']:incomplete+=1
    if incomplete:raise SystemExit(f'{incomplete} incomplete windows. See .partial and retry with smaller --step.')
if __name__=='__main__':run()
