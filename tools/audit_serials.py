"""Reconcile complete journal years separately from the live update window.

Usage: python tools/audit_serials.py --through 2026 --publish
Checkpoints are private. The only tracked output is an aggregate inventory.
When a cursor repeats records, compare distinct DOI sets, retry in a different
order and then split a year by month. Never count a short response as success.
"""
from __future__ import annotations
import argparse, calendar, gzip, hashlib, json, time
from fetch import CACHE, CONFIG, iso, now, pack, read, write, get, asdate
from metadata import doi, text
from serials import VENUES
from update import CR, FIELDS

REPORT = CONFIG / 'journal-audit.json'

def identifiers(code):
    if code in VENUES:return tuple(VENUES[code][1])
    return tuple(read(CONFIG/'catalogue-groups.json')[code].split())

def query(code, year, month=None):
    first = f'{year}-01-01' if not month else f'{year}-{month:02d}-01'
    last = f'{year}-12-31' if not month else f'{year}-{month:02d}-{calendar.monthrange(year,month)[1]}'
    ids = ','.join('issn:'+key for key in identifiers(code))
    return f'{ids},type:journal-article,from-pub-date:{first},until-pub-date:{last}'

def paths(folder,code,year):
    name=folder / f'{code}-{year}'
    return name.with_suffix('.gz'),name.with_suffix('.done')

def inspect(folder,code,year):
    payload,checkpoint=paths(folder,code,year)
    header=read(checkpoint)
    if not header or header.get('filter')!=query(code,year):
        raise ValueError(f'Invalid or missing checkpoint for {code} {year}')
    raw=payload.read_bytes()
    if header.get('sha256') and header['sha256']!=hashlib.sha256(raw).hexdigest():
        raise ValueError(f'Changed private cache for {code} {year}')
    items=json.loads(gzip.decompress(raw))
    ids={doi(v.get('DOI')) for v in items}
    if (not ids or not all(ids) or len(items)!=len(ids) or
            len(ids)!=header.get('got') or len(ids)!=header.get('total') or
            any(v.get('type')!='journal-article' for v in items)):
        raise ValueError(f'Incomplete or duplicate listing for {code} {year}')
    asdate(header['at'])
    return items,header

def retrieve(code,year):
    expected=None
    requests=received=0
    unique={}
    def collect(filters,ordered=False):
        nonlocal received,requests
        params={'filter':filters,'cursor':'*','rows':750 if ordered else 800,'select':FIELDS+',ISSN'}
        if ordered:params.update(sort='created',order='asc')
        page_ids=set()
        for _ in range(32):
            time.sleep(2.2)
            m=get(CR,dict(params),timeout=75,attempts=2)['message']
            requests+=1
            size=int(m['total-results'])
            # Avoid walking two full 32-page cursors for a journal year
            # that cannot fit in either pass. The annual total remains the check.
            if filters==annual and size>24000:return size
            before=len(page_ids)
            received+=len(m['items'])
            for item in m['items']:
                key=doi(item.get('DOI'))
                if key:
                    unique[key]=item
                    page_ids.add(key)
            if len(page_ids)>=size or len(page_ids)==before or not m.get('next-cursor'):break
            params['cursor']=m['next-cursor']
        return size
    filters=query(code,year)
    annual=filters
    expected=collect(filters)
    if len(unique)!=expected and expected<=24000:
        # Discard an incomplete traversal before the independent sorted pass.
        unique.clear()
        expected=collect(filters,True)
    if len(unique)<expected and len(identifiers(code))>2 and expected<=24000:
        # Large OR filters sometimes stall even on a fresh sorted cursor.
        # Partition by ISSN first (print and e-ISSN may overlap). Keep the
        # original yearly count as the denominator, never add subgroup counts.
        def slices(keys):
            sub=','.join('issn:'+v for v in keys)+',type:'+filters.split(',type:',1)[1]
            count=collect(sub)
            if count>800 and len(keys)>1 and len(unique)<expected:
                pivot=len(keys)//2
                slices(keys[:pivot]);slices(keys[pivot:])
        ids=identifiers(code)
        slices(ids[:len(ids)//2]);slices(ids[len(ids)//2:])
    if len(unique)<expected:
        for month in range(1,13):
            collect(query(code,year,month),True)
            if len(unique)==expected:break
    if not expected or len(unique)!=expected:
        raise ValueError(f'Unreconciled {code} {year}: {len(unique)}/{expected}')
    return list(unique.values()),dict(filter=filters,at=iso(now()),total=expected,
                   got=len(unique),pages=requests,count=received)

def ensure(folder,code,year,refresh=False,offline=False):
    payload,marker=paths(folder,code,year)
    if offline:return inspect(folder,code,year)
    if not refresh:
        try:return inspect(folder,code,year)
        except (OSError,ValueError,EOFError):pass
    items,summary=retrieve(code,year)
    raw=gzip.compress(pack(items).encode(),3)
    summary['sha256']=hashlib.sha256(raw).hexdigest()
    payload.parent.mkdir(parents=True,exist_ok=True)
    tmp=payload.with_suffix('.pending')
    tmp.write_bytes(raw)
    tmp.replace(payload)
    write(marker,summary)
    return inspect(folder,code,year)

def inventory(folder,through,**options):
    if not 2010<=through<=now().year:raise ValueError('Invalid end year')
    journals={}
    latest=[]
    for code in VENUES:
        annual=[]
        all_ids=set()
        for year in range(2010,through+1):
            items,stamp=ensure(folder,code,year,**options)
            keys={doi(r['DOI'])for r in items}
            missing=sum(not text(p.get('title')) for p in items)
            annual.append({'year':year,'total':stamp['total'],'unique':len(keys),'noTitle':missing,
                           'at':stamp['at'],'digest':hashlib.sha256('\n'.join(sorted(keys)).encode()).hexdigest()})
            latest.append(stamp['at'])
            all_ids.update(keys)
        journals[code]={'unique':len(all_ids),'years':annual}
        print(code,len(all_ids),'distinct DOIs · missing titles',sum(v['noTitle']for v in annual),flush=True)
    return {'from':2010,'through':through,'at':max(latest),'journals':journals}

def summary(report):
    """Strictly restrict the public summary to reconciled total counts and dates."""
    if (report.get('from')!=2010 or not 2010<=report['through']<=now().year or
            set(report['journals'])!=set(VENUES)):raise ValueError('Incomplete inventory')
    counts={}
    dates=[]
    for code,entry in report['journals'].items():
        ys=entry['years']
        if [p['year'] for p in ys]!=list(range(2010,report['through']+1)):
            raise ValueError('Missing or repeated journal year')
        for row in ys:
            asdate(row['at'])
            dates.append(row['at'])
            if (row['unique']!=row['total'] or row['total']<=0 or not 0<=row['noTitle']<=row['total']
                or len(row['digest'])!=64):raise ValueError('Incomplete DOI inventory')
        if not max(p['unique'] for p in ys)<=entry['unique']<=sum(p['unique'] for p in ys):
            raise ValueError('Invalid distinct DOI count')
        counts[code]=entry['unique']
    if max(dates)!=report['at']:raise ValueError('Wrong inventory timestamp')
    return {'from':2010,'through':report['through'],'at':report['at'],'counts':counts}

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--through',type=int,default=now().year)
    cli.add_argument('--publish',action='store_true',help='Replace the aggregate report after successful validation')
    cli.add_argument('--offline',action='store_true')
    cli.add_argument('--refresh',action='store_true')
    args=cli.parse_args()
    result=inventory(CACHE/'serials',args.through,refresh=args.refresh,offline=args.offline)
    print(summary(result))
    if args.publish:write(REPORT,json.dumps(result,indent=2))
