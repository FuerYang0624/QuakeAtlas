"""Replay weak historical associations. Print differences unless explicitly applied."""
from __future__ import annotations
import argparse
from associate import volcano_only
from library import DATA, CACHE, Index, Families, files, commit_works, jsonlines, save, leads, read

def replay(works, index, raw=None):
    """Recheck the same title without losing strong independent evidence.
    Cross-day doublets and family links are resolved before admitting leads.
    """
    out={};weak=set();raw=raw or {}
    for k,p in works.items():
        out[k]=p
        if p.get('model')=='整理' or k in index.associations:continue
        pairs=list(zip(p['events'],p['proof']))
        if not any(volcano_only(index.e[n],raw.get(k,p)) for n,h in pairs) and not any(h=='标题地名' or (index.e[n].get('discovered') and h in ('标题地名 · 年份','摘要地名 · 年份'))
                   for n,h in pairs):continue
        evidence=raw.get(k,{})
        if evidence.get('title')!=p['title']:evidence=p
        found=index.assign(evidence)
        for n,h in pairs:
            if volcano_only(index.e[n],evidence):continue
            if h not in ('标题地名','双震序列 · 共同研究','双震序列 · 灾区关联','版本关联') and not (
                    index.e[n].get('discovered') and h in ('标题地名 · 年份','摘要地名 · 年份')):
                found.setdefault(n,h)
        if set(found)==set(p['events']):continue
        weak.add(k)
        out[k]=dict(p,events=list(found),proof=list(found.values()))
    for group in Families(out).groups():
        if not weak.intersection(p['id']for p in group):continue
        supported=sorted({n for p in group for n,h in zip(p['events'],p['proof']) if h!='版本关联'})
        if not supported:
            for p in group:del out[p['id']]
        else:
            for p in group:
                if not p['events']or all(h=='版本关联'for h in p['proof']):
                    out[p['id']]=dict(p,events=supported,proof=['版本关联']*len(supported))
    for k,p in out.items():
        if p.get('inferred') and p['inferred'] not in out:
            out[k]={name:x for name,x in p.items()if name!='inferred'}
    if len(out)<len(works)*.93:raise ValueError('Check affected associations before a large change')
    for e in index.e.values():
        if e.get('discovered') and e['id']not in out.get(e['discovered'],{}).get('events',[]):
            raise ValueError('Check initial study for QA-%05d'%e['id'])
    return out

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    events=list(jsonlines(DATA/'events.jsonl'))
    ix=Index(events)
    w=files()
    raw={p['id']:p for p in jsonlines(CACHE/'candidates.jsonl')}
    revised=replay(w,ix,raw)
    potentials=list(leads.available(ix.leads,revised,events,read(DATA/'status.json',{}).get('withdrawn',{})))
    diff=[dict(id=k,before=w[k]['events'],after=revised.get(k,{}).get('events',[])) for k in w
          if w[k]['events']!=revised.get(k,{}).get('events')]
    save(CACHE/'review-changes.jsonl',diff)
    print('Changes',len(diff),'removed IDs',len(w)-len(revised),'unconfirmed leads',len(potentials))
    if args.write:
        save(leads.PATH,potentials)
        commit_works(revised)
