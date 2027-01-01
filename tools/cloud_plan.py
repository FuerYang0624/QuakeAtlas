"""Decide whether a scheduled pass needs fresh data or just a Pages retry.

No dependencies, API credentials or stored state outside this repository.
"""
from __future__ import annotations
import json
import os
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.request import Request, urlopen

def parse(stamp):
    return datetime.fromisoformat(stamp.replace('Z','+00:00'))

def matches_snapshot(visible,state):
    """An unchanged polling date does not imply fresh events or reading notes."""
    if isinstance(visible,str):
        return visible==state.get('at') and not state.get('ai') and not state.get('origin')
    if not isinstance(visible,dict) or visible.get('at')!=state.get('at'):
        return False
    if visible.get('ai',{})!=state.get('ai',{}):
        return False
    if 'origin' in state and (not isinstance(visible.get('origin',[]),list)
                              or visible.get('origin',[])[:1]!=state['origin'][:1]):
        return False
    return True

def choose(event,refresh,tracked,state,at,live):
    if event=='push':return 'publish'
    if event=='workflow_dispatch':return 'refresh' if refresh or tracked else 'publish'
    if event!='schedule':return 'skip'
    # Deduplicate late jobs using the last real ingestion, not commit time or
    # runner start. A manual refresh does not displace the next scheduled pass.
    if not state.get('at'):return 'refresh'
    age=at-parse(state['at'])
    previous=next(iter(state.get('runs',[])),{})
    if state.get('originCheck')==state['at']:
        # A productive server must not starve the complementary archive
        # sources, bilingual notes or network paths available only on Actions.
        if (not state.get('deep') or at-parse(state['deep'])>=timedelta(hours=22)
                or not previous.get('at') or at-parse(previous['at'])>=timedelta(hours=2)):
            return 'refresh'
    auto=previous.get('event')=='schedule' and previous.get('at')==state['at']
    if age<timedelta() or age>=timedelta(minutes=45 if auto else 25):return 'refresh'
    try:visible=live()
    except (OSError,ValueError,TimeoutError):visible=None
    return 'skip' if matches_snapshot(visible,state) else 'publish'

def record(state,old,env):
    runs=old.get('runs',[])
    event=env.get('GITHUB_EVENT_NAME')
    job=env.get('GITHUB_RUN_ID','')
    if env.get('GITHUB_ACTIONS')=='true' and job.isdecimal() and event in ('schedule','workflow_dispatch'):
        row={'event':event,'run':job,'at':state['at'],'entries':state['added'],'events':state['addedEvents']}
        runs=[row]+[r for r in runs if r.get('run')!=job]
    if runs:state['runs']=runs[:32]

def site_snapshot():
    base=os.getenv('SITE_URL','https://fueryang0624.github.io/QuakeAtlas/').rstrip('/')
    if not base.startswith('https://'):return None
    req=Request(base+'/meta.json',headers={'Cache-Control':'no-cache','User-Agent':'QuakeAtlas-PagesCheck'})
    with urlopen(req,timeout=12)as res:
        obj=json.loads(res.read(300000))
    return obj if isinstance(obj,dict) else None

if __name__=='__main__':
    event=os.environ['GITHUB_EVENT_NAME']
    manual=os.getenv('DO_REFRESH')=='true'
    target=bool(os.getenv('TRACK_EVENT') or os.getenv('TRACK_PLACE') or os.getenv('PRIORITY_DOI'))
    state=json.loads(Path('data/status.json').read_text())
    log=Path('data/origin.json')
    if log.exists():state['origin']=json.loads(log.read_text()).get('changes',[])[:1]
    action=choose(event,manual,target,state,datetime.now(timezone.utc),site_snapshot)
    print('Trigger',event,'Last data check',state.get('at'),'Plan',action,flush=True)
    if 'GITHUB_OUTPUT'in os.environ:
        with open(os.environ['GITHUB_OUTPUT'],'a') as f:print('action='+action,file=f)
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a')as f:
            print({'skip':'The current refresh is already live. No repeat requests.',
                   'publish':'Publish the current checked snapshot without polling upstream.',
                   'refresh':'Check event and publication sources, validate and publish.'}[action],file=f)
