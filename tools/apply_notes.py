"""Optional, time-bounded note generation after the catalogue is durably staged.

No third-party abstract or unvalidated response is part of the git allowlist.
"""
from library import files,commit_works,read,write,DATA,CACHE,iso,now,Families,jsonlines,pack
from notes import guide,glossary,reusable,note_key
from cloud_notes import server
import sys,time,json
from datetime import timedelta
TODO=CACHE/'queue.json'
DONE=CACHE/'validated-notes.json'
KINDS=('article','preprint','report','data')
CORE={'tsunami','geodesy','source','rupture','swot','multi','bp','waveform','aftershock'}

def stage(works,added,state,limit):
    TODO.unlink(missing_ok=True);DONE.unlink(missing_ok=True)
    fresh=set(added)
    candidates=[g[0]for g in Families(works).groups()]
    backlog=dict(state.get('pending',{}))
    cooldown={k:t for k,t in state.get('cooldown',{}).items()if t>now().date().isoformat()}
    state['cooldown']=cooldown
    def needs(p):
        return (p['kind']in KINDS and p['id'] not in cooldown and p.get('model')!='整理' and
               (not p.get('translation') or (p.get('abstractAvailable') or p.get('_abstract')) and not p.get('zh')))
    def rank(p):
        return (p['id'] not in fresh,p['id'] not in backlog,p['kind']not in ('article','preprint'),
                not bool(set(p['tags'][:2])&CORE),not p.get('_abstract'),backlog.get(p['id'],0),
                -int(p['date'].replace('-','').ljust(8,'0')),p['id'])
    pending=sorted([p for p in candidates if needs(p) and (p['id'] in fresh or p['id']in backlog or p.get('_abstract'))],key=rank)
    state['pending']={p['id']:backlog.get(p['id'],0)for p in pending[:240]}
    # An unavailable abstract cannot be replaced with a title-only conclusion.
    queue=[p for p in pending if p.get('_abstract') or not p.get('translation')][:min(16,limit)]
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
        if not target or note_key(target)!=note_key(p) or note_key(p)not in results or target.get('model')=='整理':continue
        attempted+=1
        n=reusable(results[note_key(p)],p)
        for name in ('translation','zh','en'):
            if target.get(name):n.pop(name,None)
        if 'translation'in n or ('zh'in n and 'en'in n):
            target.update(n);done+=1
        retry=state['pending'].get(k,0)+1
        if (target.get('translation') and (target.get('zh') or not target.get('abstractAvailable'))) or retry>=3:
            state['pending'].pop(k,None)
            if retry>=3:state.setdefault('cooldown',{})[k]=(now()+timedelta(days=30)).date().isoformat()
        else:state['pending'][k]=retry
    state['ai']=dict(at=iso(now()),state='ok' if done else 'skipped',completed=done,attempted=attempted)
    print('Bilingual notes',done,'of',attempted,flush=True)

def apply():
    todo=read(TODO,[])
    if not todo:return
    state=read(DATA/'status.json');works=files()
    integrate(works,state,todo,read(DONE,{}))
    commit_works(works)
    write(DATA/'status.json',json.dumps(state,ensure_ascii=False,indent=2))
if __name__=='__main__':
    if '--apply'in sys.argv:apply()
    else:generate()
