"""Optional, time-bounded note generation after the catalogue is durably staged.

No third-party abstract or unvalidated response is part of the git allowlist.
"""
from library import BJ,files,commit_works,read,write,DATA,CACHE,iso,now,Families,jsonlines,pack
from notes import guide,glossary,reusable,note_key
from cloud_notes import server
import sys,time,json
import serials
from datetime import timedelta
TODO=CACHE/'queue.json'
DONE=CACHE/'validated-notes.json'
KINDS=('article','preprint','report','data','conference')
CORE={'tsunami','geodesy','source','rupture','swot','multi','bp','waveform','aftershock'}

def stage(works,added,state,limit,*,recent_only=False):
    TODO.unlink(missing_ok=True);DONE.unlink(missing_ok=True)
    fresh=set(added)
    candidates=[g[0] for g in Families(works).groups()]
    if recent_only:
        # Registration or a late import is not a publication date. Preserve
        # older metadata without starting the model to work through history.
        day=now().astimezone(BJ).date()
        lo=(day-timedelta(days=29)).isoformat()
        candidates=[p for p in candidates if p['kind'] in ('article','preprint')
                    and p.get('basis') not in ('seen','registered')
                    and len(p.get('date',''))==10 and lo<=p['date']<=day.isoformat()]
    backlog=state.get('pending',{})
    today=now().date().isoformat()
    cooldown={k:t for k,t in state.get('cooldown',{}).items() if t>today}
    state['cooldown']=cooldown
    def needs(p):
        return (p['kind'] in KINDS and p['id'] not in cooldown and p.get('model')!='整理' and
               (not p.get('translation') or (p.get('abstractAvailable') or p.get('_abstract')) and not p.get('zh')))
    def rank(p):
        # Old title gaps are recoverable even when no abstract is returned.
        # Keep a fresh or freshly recovered abstract in this job: we never
        # persist its raw text in the public repository.
        k=p['id']
        return (k not in fresh,not bool(p.get('events')),p['kind']not in ('article','preprint'),
                not bool(set(p['tags'][:3])&CORE),backlog.get(k,0),
                not (p.get('_abstract')and not p.get('zh')),k not in backlog,
                -int(p['date'].replace('-','').ljust(8,'0')),k)
    pending=sorted((p for p in candidates if needs(p)),key=rank)
    available=[p for p in pending if p.get('_abstract') or not p.get('translation')]
    size=min(16,max(0,limit))
    new=[p for p in available if p['id']in fresh]
    queue=new[:size]
    old=[p for p in available if p['id']not in fresh]
    # Alternate recovered abstracts with old untranslated titles. Even a
    # runner interrupted partway through can make progress on both.
    old_notes=[p for p in old if p.get('_abstract') and not p.get('zh')]
    old_titles=[p for p in old if not (p.get('_abstract') and not p.get('zh'))]
    slots=size-len(queue)
    titles=min(len(old_titles),max(slots-len(old_notes),slots//4))
    queue.extend(old_notes[:slots-titles])
    for index,p in enumerate(old_titles[:titles]):
        queue.insert(min(len(queue),len(new)+2+4*index),p)
    # Preserve attempts for displaced work. Idle historical gaps are derived
    # from the catalog each round and need no unbounded status file.
    active=(p for p in pending if p['id']in fresh or p['id']in backlog or p.get('_abstract'))
    ids=dict.fromkeys(p['id'] for p in queue)
    ids.update(dict.fromkeys(p['id'] for p in active))
    state['pending']={k:backlog.get(k,0) for k in list(ids)[:240]}
    if queue:
        write(TODO,queue)
        state['ai']=dict(at=iso(now()),state='queued',queued=len(queue))
    print('Reading queue',len(queue),'pending',len(state['pending']),flush=True)
    return queue

def generate(budget=185):
    events=guide(jsonlines(DATA/'events.jsonl'))
    todo=read(TODO,[])
    if not todo:return
    results={}
    start=time.monotonic()
    with server()as run:
        for p in todo:
            if time.monotonic()-start>=budget:break
            try:note=run(p,glossary(p,events))
            except (TimeoutError,ValueError,KeyError,TypeError,IndexError,OSError) as exc:
                print('Reading interrupted',type(exc).__name__,flush=True)
                # Preserve the entry for retry without consuming a validation attempt.
                continue
            results[note_key(p)]=note
            # Persist validated successes even if the next item times out.
            write(DONE,results)
            print('Reading progress',len(results),'of',len(todo),flush=True)
    return results

def integrate(works,state,todo,results):
    done=attempted=0
    for p in todo:
        k=p['id']
        target=works.get(k)
        if (not target or target.get('revision',1)!=p.get('revision',1) or note_key(target)!=note_key(p) or
                note_key(p) not in results or target.get('model')=='整理'):continue
        attempted+=1
        n=reusable(results[note_key(p)],p)
        for name in ('translation','zh','en'):
            if target.get(name):n.pop(name,None)
        improved='translation'in n or ('zh'in n and 'en'in n)
        if improved:
            if target.get('zh') and target.get('model') and 'zh' not in n:
                n.pop('model',None)
            target.update(n);done+=1
        retry=0 if improved else state['pending'].get(k,0)+1
        complete=target.get('translation') and (target.get('zh') or not target.get('abstractAvailable'))
        if complete or retry>=3:
            state['pending'].pop(k,None)
            if not complete:state.setdefault('cooldown',{})[k]=(now()+timedelta(days=30)).date().isoformat()
        else:state['pending'][k]=retry
    state['ai']=dict(at=iso(now()),state='ok' if done else 'skipped',completed=done,attempted=attempted)
    print('Bilingual notes',done,'of',attempted,flush=True)

def apply():
    todo=read(TODO,[])
    if not todo:return
    state=read(DATA/'status.json');works=files()
    subjects=serials.load()
    integrate({**subjects,**works},state,todo,read(DONE,{}))
    commit_works(works)
    serials.commit(subjects)
    write(DATA/'status.json',json.dumps(state,ensure_ascii=False,indent=2))
if __name__=='__main__':
    if '--apply'in sys.argv:apply()
    else:generate()
