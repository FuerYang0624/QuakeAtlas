"""Check USGS title slices independently of the publication/modification feed.

Usage: ATLAS_CACHE=... python tools/warehouse_archive.py --through 2026
Run with --offline to check existing pages. Only aggregate counts are public.
The user-supplied directory must be a private cache, never the Pages output.
"""
from __future__ import annotations
import argparse,json,time
from pathlib import Path
from fetch import CACHE,CONFIG,now,BJ,read,write
from metadata import doi,merge
import usgs_works as service

TERMS=('seismic','earthquake','tsunami','aftershock','slow slip','coseismic','seismolog',
       'geodetic','geodesy','InSAR','GNSS','GPS velocit','strain rate','fault','tremor',
       'ground motion','ground shaking','liquefaction','paleoseism','megathrust',
       'crustal deformation','tectonic','subduction','ground deformation','strainmeter',
       'moment tensor','waveform','after slip','afterslip','rupture process','seismograph',
       'source inversion','surface rupture')
# These two broad requests can repeat a few IDs across adjacent pages.
SLICED={'earthquake','seismic'}

def retrieve(root,term,year,n,day,offline):
    size=190 if year else 150
    key=term.lower().replace(' ','-')+('-y'+str(year) if year else '')+('' if year and n==1 else '-'+str(n))
    f=root/(key+'.json')
    if not f.exists() and not offline:
        time.sleep(5)
        params=dict(title=term,startYear=year or 2010)
        if year:params['endYear']=year
        rows,total=service.page(params,n,size)
        ids=[str(v['indexId']) for v in rows]
        if len(ids)!=len(set(ids)) or any(term.casefold() not in v['title'].casefold() for v in rows):
            raise ValueError('Unstable USGS title page '+key)
        write(f,dict(q=term,year=year,n=n,size=size,total=total,found=len(rows),distinct=ids,
            noterm=0,selected=[p for v in rows if (p:=service.warehouse(v,day))],
            done=(n-1)*size+len(rows)>=total))
    r=read(f)
    if (not isinstance(r,dict) or r.get('q')!=term or r.get('year')!=year or r.get('n')!=n or
            r.get('size')!=size or r.get('noterm')!=0 or r.get('total',-1)<0 or
            len(r.get('distinct',[]))!=r.get('found') or len(set(r['distinct']))!=r['found'] or
            r['found']>size or not r['done'] and r['found']!=size or not isinstance(r.get('selected'),list)):
        raise ValueError('Invalid USGS title checkpoint '+key)
    return r

def scan(root,through,offline=False):
    if not 2010<=through<=now().astimezone(BJ).year:raise ValueError('Year outside catalogue')
    day=now().astimezone(BJ).date().isoformat()
    counts={};docs={};ids=set();calls=0
    for term in TERMS:
        unique=set()
        years=range(2010,through+1) if term in SLICED else (None,)
        for year in years:
            subtotal=None;received=0
            for n in range(1,101):
                page=retrieve(root,term,year,n,day,offline)
                calls+=1
                current={str(k) for k in page['distinct']}
                if subtotal is None:subtotal=page['total']
                if (unique & current or subtotal!=page['total'] or len(current)!=page['found']
                        or not all(k and k!='None' for k in current)):
                    raise ValueError('Unreconciled USGS results for '+term)
                unique.update(current);received+=page['found']
                for p in page['selected']:
                    if (not doi(p['id']) or p.get('sources')!=[service.NAME]
                        or p.get('mirror','').split('/')[-1] not in current):
                        raise ValueError('Mismatched USGS metadata')
                    if p['date'][:4]<=str(through):
                        docs[p['id']]=merge(p,docs.get(p['id']))
                if page['done']:break
            else:raise ValueError('USGS page cap')
            if received!=subtotal:raise ValueError('Incomplete USGS series for '+term)
        counts[term]=len(unique)
        ids.update(unique)
    return docs,dict(firstYear=2010,through=through,source=service.DOCS,byYear=sorted(SLICED),
                     pages=calls,terms=counts,matches=sum(counts.values()),unique=len(ids),eligible=len(docs))

REPORT=CONFIG/'warehouse-audit.json'

def summary(report):
    first,end=report['firstYear'],report['through']
    counts=report['terms']
    if (first!=2010 or end<first or set(counts)!=set(TERMS) or report['source']!=service.DOCS
        or set(report['byYear'])!=SLICED or report['pages']<len(TERMS)+(end-first)*len(SLICED)
        or not all(isinstance(x,int) and x>=0 for x in counts.values())
        or not 0<report['eligible']<=report['unique']<=report['matches']==sum(counts.values())
        or report['unique']<max(counts.values())):
        raise ValueError('Incomplete USGS coverage receipt')
    return dict(start=first,through=end,terms=len(counts),unique=report['unique'],checked=report['checked'])

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--cache',type=Path,default=CACHE/'warehouse-archive')
    a.add_argument('--through',type=int,default=now().astimezone(BJ).year)
    a.add_argument('--offline',action='store_true')
    a.add_argument('--publish',action='store_true',help='save aggregate inventory only')
    args=a.parse_args()
    docs,summary=scan(args.cache,args.through,args.offline)
    write(args.cache/'items.jsonl',''.join(json.dumps(p,ensure_ascii=False)+'\n'for p in docs.values()))
    if args.publish:
        summary['checked']=now().astimezone(BJ).date().isoformat()
        write(CONFIG/'warehouse-audit.json',json.dumps(summary,ensure_ascii=False,indent=2))
    print(len(TERMS),summary['pages'],summary['matches'],summary['unique'],len(docs))
if __name__=='__main__':main()
