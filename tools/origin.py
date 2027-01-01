"""Optional QuakeAtlas server process. Uses one private, repository-only deploy key.

The GitHub workflow remains independent. The service never downloads or
executes code from an unapproved tools tree. It pushes a fast-forward
commit of explicitly allowed public data only, and only on content changes.
"""
from __future__ import annotations
import argparse,contextlib,fcntl,hashlib,json,os,re,shlex,signal,subprocess,sys,tempfile,time
from datetime import timedelta
from pathlib import Path
from threading import Event,Lock,Thread
from fetch import asdate,iso,now,read,write
import live_events

BRANCH='refs/heads/main'
REMOTE='git@github.com:FuerYang0624/QuakeAtlas.git'
GIT_LOCK=Lock()
STOP=Event()
READING=Event()
EXPEDITE=Event()
RAPID={'data/events.jsonl','data/reserve.jsonl'}
REGULAR=RAPID|{'data/subjects.jsonl','data/leads.jsonl','data/status.json','site/metrics/journals.json'}
PRODUCTS=set('comet.jsonl models.jsonl ngl.jsonl ngl-offsets.json water.jsonl water-checks.json pmel.json sea-level.json coseis.json aria.json gsi.json esm.json nied.json nz-slip.json'.split())
REGULAR.update('data/observations/'+p for p in PRODUCTS)
PUBLIC_LOG='data/origin.json'

def allowed(name,kind):
    if kind=='readings':
        return name in ('data/subjects.jsonl','data/status.json') or bool(re.fullmatch(r'data/works/[0-9a-f]\.jsonl',name))
    if name==PUBLIC_LOG:return True
    if kind=='events':return name in RAPID
    return name in REGULAR or bool(re.fullmatch(r'data/works/[0-9a-f]\.jsonl',name))

def substantive(paths):
    return bool(set(paths)-{'data/status.json','data/reserve.jsonl','data/leads.jsonl',
                            'data/observations/water-checks.json',PUBLIC_LOG,'site/metrics/journals.json'})

def due(last,at,minutes):
    if not last:return True
    delta=at-asdate(last)
    return delta<timedelta(0) or delta>=timedelta(minutes=minutes)

def git(cwd,*args,timeout=150):
    return subprocess.check_output(['git',*args],cwd=cwd,text=True,timeout=timeout).strip()

def boundary(home):
    if home.stat().st_mode&0o077:raise ValueError('Use a private origin directory')
    key=home/'repo_key'
    if not key.is_file() or key.is_symlink() or key.stat().st_mode&0o077:raise ValueError('Unsafe key permissions')
    if not (home/'known_hosts').is_file():raise ValueError('Expected a pinned server fingerprint')
    os.environ['GIT_SSH_COMMAND']=shlex.join(['ssh','-F','/dev/null','-o','ConnectTimeout=16',
        '-o','IdentitiesOnly=yes','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes',
        '-o','UserKnownHostsFile='+str(home/'known_hosts'),'-i',str(key)])
    os.environ['GIT_TERMINAL_PROMPT']='0'
    os.environ.pop('SSH_AUTH_SOCK',None)
    if git(home/'repo','remote','get-url','origin')!=REMOTE or git(home/'repo','remote','get-url','--push','origin')!=REMOTE:
        raise ValueError('Unexpected remote')
    lock=open(home/'lock','a')
    fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
    return lock

@contextlib.contextmanager
def checkout(home):
    repo=home/'repo'
    with tempfile.TemporaryDirectory(prefix='check-',dir=home) as tmp:
        cwd=Path(tmp)/'src'
        with GIT_LOCK:
            git(repo,'fetch','--quiet','--no-tags','origin',BRANCH)
            base=git(repo,'rev-parse','FETCH_HEAD')
            pins=read(home/'release.json')
            for component in ('tools','requirements.txt'):
                if git(repo,'rev-parse',base+':'+component)!=pins[component]:
                    raise ValueError('Inspect and redeploy updated source before running')
            mode=git(repo,'ls-tree','-r',base)
            if any(not line.startswith(('100644 blob ','100755 blob '))for line in mode.splitlines()):
                raise ValueError('Non-regular files in checkout')
            git(repo,'worktree','add','--quiet','--detach',str(cwd),base)
        try:yield cwd,base
        finally:
            with GIT_LOCK:
                # Remove only this newly-created disposable checkout.
                git(repo,'worktree','remove','--force',str(cwd))

def helper(cwd,tool,*args,limit=900):
    # Child programs receive neither a Git configuration nor an API token.
    env={k:v for k,v in os.environ.items()if k in ('LANG','LC_ALL','PATH','TZ')}
    env.update(HOME=str(cwd.parent),PYTHONDONTWRITEBYTECODE='1',PYTHONUNBUFFERED='1',
               ATLAS_CACHE=str(cwd.parent/'cache'))
    subprocess.run([sys.executable,'-E',str(cwd/'tools'/tool),*args],
                   cwd=cwd,env=env,timeout=limit,check=True)

def changes(cwd,kind):
    names=git(cwd,'ls-files','--modified','--others','--exclude-standard','--','data','site/metrics').splitlines()
    if any(not allowed(v,kind) or not (cwd/v).is_file()for v in names):
        raise ValueError('Unexpected output file')
    return sorted(set(names))

def send(cwd,base,kind,names):
    with GIT_LOCK:
        def head():return git(cwd,'ls-remote','--exit-code','origin',BRANCH).split()[0]
        if head()!=base:return False
        git(cwd,'add','--',*names)
        staged=git(cwd,'diff','--cached','--name-only').splitlines()
        if not staged or not set(staged)<=set(names) or any(not allowed(v,kind)for v in staged):
            raise ValueError('Unexpected staged changes')
        git(cwd,'-c','user.name=QuakeAtlas','-c','user.email=quakeatlas@users.noreply.github.com',
            'commit','--quiet','-m',f'Update verified {kind} from the QuakeAtlas server · {iso(now())}')
        sha=git(cwd,'rev-parse','HEAD')
        try:git(cwd,'push','--quiet','origin','HEAD:'+BRANCH)
        except (subprocess.CalledProcessError,subprocess.TimeoutExpired):
            if head()!=sha:raise
        if head()!=sha:return False
        print(kind,'published',sha,flush=True)
        return True

def mark(cwd,kind,at,events,entries,checks):
    previous=read(cwd/PUBLIC_LOG,{}).get('changes',[])
    record=dict(path=kind,at=at,events=events,entries=entries,
                sources=sorted(k for k,r in checks.items() if r.get('status')=='ok'))
    write(cwd/PUBLIC_LOG,{'changes':[record,*previous[:11]]})

def inspect(home,kind,*,dry=False,force=False):
    begun=iso(now())
    receipt=home/(kind+'.json')
    prior=read(receipt,{})
    packet=None
    if kind=='events':
        packet=live_events.capture()
        digest=live_events.fingerprint(packet)
        if not force and not dry and (digest==prior.get('digest') and not due(prior.get('verified'),now(),60)):
            write(receipt,{**prior,'checked':packet['at'],'reachable':list(packet['feeds'])})
            print(kind,packet['at'],'unchanged',sorted(packet['feeds']),flush=True)
            return True
    with checkout(home) as (cwd,base):
        before=read(cwd/'data/status.json',{})
        if kind=='events':
            path=cwd.parent/'packet.json'
            write(path,packet)
            helper(cwd,'live_events.py',str(path),limit=100)
            with (cwd/'data/events.jsonl').open() as file:
                added=sum(1 for l in file if l.strip())-sum(1 for l in git(cwd,'show','HEAD:data/events.jsonl').splitlines() if l.strip())
            checks={key:dict(status='ok') for key in packet['feeds']}
            report=dict(checked=packet['at'],verified=packet['at'],digest=digest,
                        reachable=list(packet['feeds']),events=added,entries=0,base=base)
        else:
            if not force and not dry and not due(before.get('at'),now(),23):
                print(kind,'recent complete snapshot',before['at'],flush=True)
                return True
            checkpoint=read(home/'checkpoint.json',{})
            if not dry and checkpoint.get('base')==base:
                # Replay only control state (not material metadata) on an
                # unchanged branch. Never inherit a cursor after a race.
                saved=checkpoint['state']
                for key in ('rotations','openNext','offset','versionAfter','checks','iscQueue'):
                    if key in saved:before[key]=saved[key]
                write(cwd/'data/status.json',before)
            helper(cwd,'update.py','--origin',limit=1060)
            state=read(cwd/'data/status.json')
            checks={k:v for k,v in state['checks'].items()if (v.get('checked') or '')>=begun}
            if not any(checks.get(key,{}).get('status')=='ok' for key in
                       ('venues','cr','core','oa','domestic','earth','dc','warehouse','eadirect','europe')):
                raise ValueError('No verified scholarly source')
            report=dict(checked=state['at'],events=state['addedEvents'],entries=state['added'],
                        successful=sum(v['status']=='ok' for v in checks.values()),
                        queried=len(checks),base=base)
        names=changes(cwd,kind)
        changed=substantive(names)
        print(kind,report,'material change',changed,flush=True)
        if changed:
            mark(cwd,kind,report['checked'],report['events'],report['entries'],checks)
            if kind!='events':
                try:helper(cwd,'journal_metrics.py','--if-needed',limit=95)
                except (subprocess.CalledProcessError,subprocess.TimeoutExpired):
                    print('Using the last verified journal table',flush=True)
                helper(cwd,'build.py',limit=300)
                helper(cwd,'validate.py',limit=300)
            # Fast events have already passed the bounded origin/ID checks.
            # Every push gets full validation by Pages before it is visible.
            if not dry and not send(cwd,base,kind,changes(cwd,kind)):return False
            if kind=='events' and not dry:EXPEDITE.set()
        if not dry:
            if kind=='literature':
                try:
                    from deepseek_notes import SOURCE_FILE
                    texts=read(cwd.parent/'cache'/SOURCE_FILE,{})
                    if texts and (home/'reading.json').is_file():
                        write(home/SOURCE_FILE,dict(until=iso(now()+timedelta(hours=48)),texts=texts))
                except Exception as exc:
                    print('Reading handoff skipped',type(exc).__name__,flush=True)
            if kind=='literature' and not changed:
                write(home/'checkpoint.json',dict(base=base,state=state))
            write(receipt,{**report,'published':changed})
        return True

def publish_readings(home,*,cache_only=False):
    """No role in adding or publishing raw data. A failed note is nonfatal."""
    if not (home/'deepseek.key').is_file() or not read(home/'reading.json',{}).get('enabled'):
        return True
    with checkout(home) as (cwd,base):
        last=read(home/'reading-check.json',{}).get('checked')
        if not cache_only and last and not due(last,now(),20):
            # A service restart with the same snapshot is not a signal
            # to spend another batch. A newer ingestion bypasses the guard.
            state=read(cwd/'data/status.json',{})
            if (state.get('at') or '') <= last:
                if (state.get('ai',{}).get('at') or '') >= last:
                    print('Reading batch already checked',last,flush=True)
                    return True
                cache_only=True
        flags=['--cache-only'] if cache_only else []
        helper(cwd,'deepseek_notes.py','--home',str(home),*flags,limit=300)
        names=changes(cwd,'readings')
        if not substantive(names):return True
        import note_delta
        note_delta.verify(cwd,base,names)
        if names != changes(cwd,'readings'):raise ValueError('Reading set changed')
        if not send(cwd,base,'readings',names):return False
        # A note-only commit preserves all source cursors and event IDs.
        # Do not reset a quiet reader to the same journal window every round.
        checkpoint=read(home/'checkpoint.json',{})
        if checkpoint.get('base')==base:
            checkpoint['base']=git(cwd,'rev-parse','HEAD')
            write(home/'checkpoint.json',checkpoint)
        return True

def reading_loop(home):
    while not STOP.is_set():
        if not READING.wait(4):continue
        READING.clear()
        if STOP.is_set():return
        try:
            if not publish_readings(home) and not STOP.wait(15):
                # Reuse validated answers, but never pay to rerun on a race.
                publish_readings(home,cache_only=True)
        except Exception as exc:
            print('Reading service skipped',type(exc).__name__,flush=True)

def loop(home,kind,seconds):
    failed=0
    expedited=False
    while not STOP.is_set():
        start=time.monotonic()
        try:
            if not inspect(home,kind,force=expedited):
                print(kind,'main changed during review; repeat against new head',flush=True)
                STOP.wait(90);continue
            if kind=='literature':READING.set()
            expedited=False
            failed=0
            delay=max(60,seconds-(time.monotonic()-start))
        except Exception as exc:
            failed+=1
            # Do not put credentials, request URLs, or repository data in a log.
            print(kind,iso(now()),'check failed',type(exc).__name__,flush=True)
            delay=min(1800,90*2**min(5,failed-1))
        if kind=='literature' and not failed:
            if EXPEDITE.wait(delay) and not STOP.is_set():
                # Coalesce signals; never spin up competing full passes.
                expedited=True
                STOP.wait(max(0,600-(time.monotonic()-start)))
                EXPEDITE.clear()
        else:STOP.wait(delay)

def serve(home):
    from live_research import monitor
    def stop(*_):
        STOP.set()
        EXPEDITE.set()
        READING.set()
    for sig in (signal.SIGINT,signal.SIGTERM):
        signal.signal(sig,stop)
    threads=[Thread(target=loop,args=(home,code,interval)) for code,interval in
             [('events',180),('literature',1800)]]
    threads.append(Thread(target=reading_loop,args=(home,)))
    threads.append(Thread(target=monitor,args=(home,EXPEDITE,STOP)))
    for t in threads:t.start()
    for t in threads:t.join()

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--home',type=Path,required=True)
    ap.add_argument('--once',choices=('events','literature'))
    ap.add_argument('--dry',action='store_true')
    opt=ap.parse_args()
    if opt.dry and not opt.once:ap.error('Dry checks require --once')
    base=opt.home.resolve()
    with boundary(base):
        if opt.once:
            if not inspect(base,opt.once,dry=opt.dry,force=True):sys.exit(2)
        else:serve(base)
