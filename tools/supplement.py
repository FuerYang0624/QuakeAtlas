"""Find public abstracts by DOI. The private local cache is excluded from git and Pages."""
from metadata import *
from catalogue import jsonlines
from collections import Counter

OA_FIELDS='id,doi,title,publication_date,authorships,primary_location,type,abstract_inverted_index,is_retracted,language'
API='https://api.openalex.org/works'
CORE_VENUES={
 'S59098468':'Bulletin of the Seismological Society of America',
 'S183957208':'Seismological Research Letters',
 'S4387284412':'Seismica',
 'S130797008':'Earth, Planets and Space',
 'S4210228715':'Journal of Geophysical Research: Solid Earth',
 'S108821158':'Geophysical Journal International',
 'S195250905':'Tectonophysics',
 'S198209080':'Journal of Seismology',
 'S4306546413':'Earthquake Science',
 'S2764507095':'Geodesy and Geodynamics',
 'S2736757063':'Geoscience Letters',
 'S78180602':'Pure and Applied Geophysics',
 'S36624081':'Geophysical Research Letters',
 'S119230507':'Earth and Planetary Science Letters',
 'S125754415':'Proceedings of the National Academy of Sciences'}
CORE_VENUES.update(read(CONFIG/'openalex-companion.json'))

def lookup(keys,timeout=27):
    if not keys:return []
    assert len(keys)<=80
    values=get(API,{'filter':'doi:'+'|'.join(keys),'per_page':len(keys),'select':OA_FIELDS},timeout=timeout,attempts=1)
    return [v for v in values['results'] if doi(v.get('doi'))in keys]

def candidates(works,ignore_seen=False):
    for p in works:
        key=p['id']
        if p.get('kind') not in ('article','preprint','conference') or p.get('model')=='整理':continue
        if p.get('_abstract') or p.get('zh') or (p.get('abstractAvailable') and not ignore_seen):continue
        if not doi(key) or '|' in key or ',' in key or ':' in key:continue
        yield key

def plan(works,known,state,revisits,*,since=''):
    """Share one <=80-DOI lookup. Return the checkpoint, do not advance on failure."""
    from bisect import bisect_right
    today=now().date().isoformat()
    cooldown=state.get('cooldown',{})
    def eligible(p):
        return cooldown.get(p['id'],'')<=today and p.get('date','')>=since
    fresh=sorted(candidates(p for k,p in works.items() if k not in known),
                 key=lambda k:(works[k]['kind']not in ('article','preprint'),k))
    remaining=[p for k,p in works.items()if k in known and eligible(p)]
    older=sorted(candidates(remaining))
    start=int(state.get('backfill',0))%max(1,len(older))
    missing=(older[start:]+older[:start])[:16]
    # A public work may say an abstract was available in a prior run. Its
    # text is deliberately absent in the next checkout. Fetch it again only
    # if the guide is still missing, using a stable, circular DOI cursor.
    recover=sorted(candidates((p for p in remaining if p.get('abstractAvailable')),ignore_seen=True))
    offset=bisect_right(recover,state.get('readingAfter',''))
    recover=(recover[offset:]+recover[:offset])[:16]
    pending=[k for k in state.get('pending',{}) if k in works and k in known
             and eligible(works[k]) and doi(k) and not any(c in k for c in '|:,')
             and not works[k].get('zh') and not works[k].get('_abstract')
             and works[k].get('model')!='整理']
    # Spare capacity returns to fresh records, then to the existing queue.
    batch=list(dict.fromkeys(fresh[:20]+revisits[:20]+missing+recover+
                             pending[:8]+fresh[20:]+pending[8:]))[:80]
    checkpoint={'backfill':start+len(missing)}
    if recover:checkpoint['readingAfter']=recover[-1]
    return batch,checkpoint

def bulk():
    output=CACHE/'harvest'/'oa';output.mkdir(parents=True,exist_ok=True)
    ids=sorted(candidates(jsonlines(CACHE/'candidates.jsonl')))
    done={r['doi'] for f in output.glob('batch-*.done') for r in json.loads(f.read_text())}
    ids=[k for k in ids if k not in done]
    count=Counter()
    print('Queries',len(ids))
    for i in range(0,len(ids),80):
        batch=ids[i:i+80]
        target=output/('batch-'+hashlib.sha256(pack(batch).encode()).hexdigest()[:16]+'.gz')
        if target.exists():continue
        time.sleep(2.6)
        try:rows=lookup(batch,45)
        except RateLimited:print('rate limit');break
        except (OSError,ValueError) as exc:
            print('Error',i,type(exc).__name__);count['error']+=1
            if count['error']>=3:break
            continue
        target.with_suffix('.tmp').write_bytes(gzip.compress(pack(rows).encode('utf-8'),2))
        target.with_suffix('.tmp').replace(target)
        write(target.with_suffix('.done'),[{'doi':k} for k in batch])
        count.update(request=len(batch),found=len(rows),abstracts=sum(bool((openalex(v)or{}).get('_abstract')) for v in rows))
        if i%400==0:print(dict(count),flush=True)
    print(dict(count))
if __name__=='__main__':bulk()
