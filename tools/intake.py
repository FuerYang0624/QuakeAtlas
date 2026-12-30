"""Local, auditable replay of one harvest. All API bodies remain outside version control."""
from __future__ import annotations
from associate import *
import rapid,fieldnotes,scope_filter,isc_links
from catalogue import save,jsonlines
from collections import Counter
from collections.abc import Iterable

def parse(source,a):
    return {'oa':openalex,'cr':crossref,'dc':datacite}[source](a)
def read_raw(folder):
    for src in ['cr','oa','dc','arx']:
        srcdir=folder/src
        for f in sorted(srcdir.glob('*.gz' if src!='arx' else '*.xml')):
            if src=='arx':yield from arxiv(f.read_text());continue
            for a in json.loads(gzip.decompress(f.read_bytes())):
                try:yield parse(src,a)
                except (ValueError,KeyError,IndexError,TypeError,AttributeError)as ex:print('Skip malformed record',src,type(ex).__name__)
def direct_events(group):
    """An inherited association cannot serve as the only evidence for itself."""
    return sorted({v for p in group for i,v in enumerate(p.get('events',()))
                   if i>=len(p.get('proof',())) or p['proof'][i]!='版本关联'})

def reconcile_versions(works,held=None):
    """Refresh indirect references after changing a source, excluding or withdrawing it."""
    for group in Families(works).groups():
        if not any('版本关联' in p.get('proof',()) for p in group):continue
        ids=direct_events(group)
        for p in group:
            if '版本关联' not in p.get('proof',()):continue
            key=p['id']
            if not ids:
                works.pop(key)
                if held is not None:held[key]='association'
            elif len(set(p['proof']))==1 and ids!=p['events']:
                works[key]=dict(p,events=ids,proof=['版本关联']*len(ids))
            elif not set(p['events']).issubset(ids):
                evidence=[(i,v) for i,v in zip(p['events'],p['proof']) if i in ids]
                works[key]=dict(p,events=[i for i,v in evidence],proof=[v for i,v in evidence])

def documents(library):
    """Each related identifier remains reachable. A duplicate grouping never erases one."""
    counts=Counter()
    for g in Families(library).groups():
        ids=direct_events(g)
        if not ids:continue
        for p in g:
            if not p.get('events'):
                p.update(events=ids,proof=['版本关联']*len(ids),tags=topics(p['title'],p.get('_abstract','')))
            if p.get('_abstract') or 'terms' not in p:
                p['terms']=terms(p['title'],p.get('_abstract',''))
            scope_filter.assess_abstract(p)
            counts[p['kind']]+=1
            yield p
def collect(rows,index:Index,known=None,held=None,*,references=None):
    # Do not mutate the last checked version while testing a changed record.
    library=known.copy() if known is not None else {}
    new=set()
    for source in rows:
        if not source:continue
        # A replay can contain a candidate tested on a previous snapshot.
        # Only the checked library may carry forward a prior association.
        # Do not let a match mutate the source, even on an unsuccessful pass.
        p=source.copy()
        for field in ('events','proof','_pinned'):p.pop(field,None)
        key=p['id']
        if key in library:
            fresh=merge(p,library[key]) if known is not None else merge(library[key],p)
            if library[key].get('events') and fresh.get('title')==library[key].get('title')and not fresh.get('_abstract'):
                library[key]=fresh;continue
            p=fresh
        library[key]=p
        new.add(key)
    for k in sorted(new):
        p=library[k]
        rejected=scope_filter.reason(p)
        if rejected in ('health','social','application'):
            if not p.get('events'):
                library.pop(k)
                if held is not None and known and k in known:held[k]=rejected
            continue
        if p.get('_pinned'):continue
        if '_eventDay' in p:match=rapid.origin_match(p,index)
        elif k.startswith('igp-'):match=fieldnotes.match(p,index)
        else:match=index.assign(p)
        if not match and not p.get('events') and references and k in references and k not in getattr(index,'context_only',{}):
            match=isc_links.corroborate(p,index,references[k])
            if match:p['sources']=sorted(set(p['sources'])|{'ISC'})
        if not match:
            # A later abstract may identify a different earthquake even if
            # the DOI and title did not change. Do not let a duplicate inherit it.
            if contradicts_place_link(p,index):
                library.pop(k)
                if held is not None and known and k in known:held[k]='association'
                continue
            # A re-titled record cannot silently retain an old event. Keep the
            # reason separate from withdrawals and allow a future corrected link.
            if held is not None and known and k in known and not p.get('events'):
                held[k]='association'
            continue
        p.update(events=list(match),proof=list(match.values()),tags=topics(p['title'],p.get('_abstract','')))
    # Related DOIs must pass the same check, even when they inherit an event.
    accepted={}
    for p in documents(library):
        key=p['id']
        why=scope_filter.reason(p)
        if not why:
            accepted[key]=p
            if held is not None:held.pop(key,None)
            continue
        previous=known.get(key) if known is not None else None
        if not previous:continue
        # Partial refreshes of a DOI sometimes lose the abstract. Keep the
        # previous snapshot only for an identical edition and a neutral result.
        if (why=='unconfirmed' and p.get('title')==previous.get('title') and
                p.get('revision',1)==previous.get('revision',1) and
                not scope_filter.NON_PHYSICAL.search(scope_filter.norm(p.get('_abstract',''))) and
                not scope_filter.reason(previous)):
            accepted[key]=previous
        elif held is not None:held[key]=why
    reconcile_versions(accepted,held)
    if held is not None and known:
        for key in known.keys()-accepted.keys():
            if '版本关联' in known[key].get('proof',()):held.setdefault(key,'association')
    return accepted
def main():
    catalog=list(jsonlines(CACHE/'draft.jsonl'))
    ix=Index(catalog);print('events',len(ix.e),'aliases',len(ix.byname),flush=True)
    counts=Counter()
    def rows():
        for p in read_raw(CACHE/'harvest'):
            if p:counts[p['sources'][0]]+=1
            yield p
        yield from jsonlines(CACHE/'manual.jsonl')
    works=collect(rows(),ix)
    print('normalized',counts,'work IDs',len(works),flush=True)
    save(CACHE/'candidates.jsonl',sorted(works.values(),key=lambda p:p['id']))
    grouped=list(Families(works).groups())
    byev=Counter(i for g in grouped for i in g[0]['events'])
    print('groups',len(grouped),Counter(g[0]['kind']for g in grouped),'abstract',sum(bool(p.get('_abstract'))for p in works.values()),'events',len(byev))
    print('common',[(ix.special.get(i,{}).get('zh',i),n) for i,n in byev.most_common(22)])
    for k in ['us7000u61t','us6000u43g','us6000t7zc','us6000t7zp','us6000jlqa','us6000jllz']:
        e=ix.bykey[k]; print(k,e,ix.special[e]['zh'],Counter(g[0]['kind']for g in grouped if e in g[0]['events']))
if __name__=='__main__':main()
