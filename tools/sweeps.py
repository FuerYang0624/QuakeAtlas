"""Small, restart-safe targeted searches complement the overlapping literature streams."""
from __future__ import annotations
import re
from datetime import timedelta
from associate import aliases,region_aliases,fold
from fetch import CONFIG,asdate,iso,read

# These are minimum ages, not a promise of exact execution times.
MILESTONES=(0,1,3,7,14,30,60,90)
def stamp_success(history,targets,completed,at):
    # Record only responses actually received. A timed-out request or rate limit
    # must never consume an event's next opportunity.
    changes={}
    for query in completed:
        for i in targets.get(query,()):
            key=str(i)
            prev=history.get(key,{})
            if prev.get('checked')==iso(at) and key not in changes:continue
            changes[key]=dict(checked=iso(at),query=query,round=int(prev.get('round',0))+1)
    history.update(changes)

def label_list(e,special):
    """Rotate local names and English equivalents, falling back to regional names."""
    main=list(special.get(e['id'],{}).get('aliases',[]))
    local=sorted(aliases(e),key=lambda x:(-len(x),x))
    regional=sorted(region_aliases(e),key=lambda x:(len(x.split())>3,-len(x),x))
    kept=[];seen=set()
    for name in main+local+regional:
        key=fold(name)
        if len(name)>58 or len(key)<2 or key in seen or key.isdigit():continue
        kept.append(name);seen.add(key)
    if not kept:return []
    # If both scripts are available, use the other script on the next pass.
    cn=lambda x:bool(re.search('[\u3400-\u9fff]',x))
    other=next((k for k,v in enumerate(kept) if cn(v)!=cn(kept[0])),None)
    if other is not None:kept.insert(1,kept.pop(other))
    return kept

def query_name(clue,year):
    return clue+' '+year+(' 地震' if re.search('[\u3400-\u9fff]',clue) else ' earthquake')

def planned(events,ix,history,at,limit=3):
    """Give priority to brand new events, then the oldest overdue milestones.

    One successful check at age 15 days covers the first five phases. Never force
    a backlog of eight requests for a single event after a long outage.
    """
    result=[];targets={}
    priority_set={ix.bykey[k]for k,_ in read(CONFIG/'watch.json',[])if k in ix.bykey}
    for e in events:
        origin=asdate(e['t'])
        age=(at-origin).days
        if age<0 or age>105:continue
        prior=history.get(str(e['id']),{})
        stage=max(d for d in MILESTONES if d<=age)
        if prior and asdate(prior['checked'])>=origin+timedelta(days=stage):continue
        priority=0 if age<2 else 1 if e['id']in priority_set else 2
        # Keep large events visible, but give overdue smaller events a turn.
        rank=(priority,-(age-stage),-e['m'],e['id'])
        result.append((rank,e,prior))
    choices=[]
    for rank,e,prior in sorted(result):
        labels=label_list(e,ix.special)
        if not labels:continue
        count=int(prior.get('round',0))
        label=labels[count%len(labels)]
        y=e['t'][:4]
        query=query_name(label,y)
        if len(labels)>1 and query==prior.get('query'):
            query=query_name(labels[(count+1)%len(labels)],y)
        if query not in targets:
            if len(choices)>=limit:continue
            choices.append((query,y+'-01-01'))
        targets.setdefault(query,set()).add(e['id'])
    return choices,targets
