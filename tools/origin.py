"""Optional QuakeAtlas server process. Uses one private, repository-only deploy key.

The GitHub workflow remains independent. The service never downloads or
executes code from an unapproved tools tree. It pushes a fast-forward
commit of explicitly allowed public data or a completed inspection receipt.
"""
from __future__ import annotations
import argparse,contextlib,fcntl,hashlib,json,os,re,shlex,signal,subprocess,sys,tempfile,time
from datetime import timedelta
from pathlib import Path
from threading import Event,Lock,Thread
from typing import NamedTuple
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

INTERVAL = 30 * 60
EARLY = 10 * 60
SCHOLARLY = ('venues','cr','core','oa','domestic','earth','dc','warehouse','eadirect','europe',
             'repositories','arxiv','egujournals','geoatom','hep','wee','castch','castpg','castdd',
             'jggs','dzyj','nldz','whu','dd','dz','zg','ief','iem','igp','gec','pku','thematic')


def verified_search(checks):
    return any(checks.get(k,{}).get('status')=='ok' for k in SCHOLARLY)


class Deferred(NamedTuple):
    checked: str
    seconds: float


def remaining(previous, status, instant):
    """Resume a cadence after a restart or an intervening cloud pass.

    A local successful pass keeps its start-to-start schedule. A newer
    successful remote pass becomes the anchor if we have no start time.
    Ignore malformed receipts and clocks in the future.
    """
    def valid(value):
        if not isinstance(value,str) or not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ',value):
            return None
        try:
            stamp=asdate(value)
        except ValueError:
            return None
        return stamp if stamp<=instant else None
    done=valid(previous.get('checked'))
    remote=valid(status.get('at'))
    if 'checks' in status and not verified_search(status['checks']):remote=None
    if done and (not remote or remote<=done):
        start=valid(previous.get('started'))
        anchor=start if start and start<=done else done
    else:
        anchor=remote
    if not anchor:return None
    delay=INTERVAL-(instant-anchor).total_seconds()
    return Deferred(iso(max(t for t in (done,remote) if t)),delay) if delay>0 else None


def public_probes(home,previous,packet=None):
    """Expose only validated UTC timestamps. Keep IDs, logs and settings private."""
    signals=read(home/'research-feeds.json',{})
    bulletin=read(home/'events.json',{})
    result={}
    for name in ('usgs','cenc','journals','eartharxiv','datacite'):
        values=[previous.get(name)]
        if name in ('usgs','cenc'):
            if name in bulletin.get('reachable',[]):values.append(bulletin.get('checked'))
            if packet and name in packet['feeds']:values.append(packet['at'])
        else:
            values.append(signals.get(name,{}).get('at'))
        for value in values:
            if not isinstance(value,str) or not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ',value):continue
            try:
                if asdate(value)<=now() and value>result.get(name,''):result[name]=value
            except ValueError:
                pass
    return result


def mark(cwd,kind,at,events,entries,checks,*,home,packet=None):
    public=read(cwd/PUBLIC_LOG,{})
    previous=public.get('changes',[])
    record=dict(path=kind,at=at,events=events,entries=entries,
                sources=sorted(k for k,r in checks.items() if r.get('status')=='ok'))
    probes=public_probes(home,public.get('probes',{}),packet)
    write(cwd/PUBLIC_LOG,{'changes':[record,*previous[:11]],'probes':probes})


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
            if not force and not dry and (wait:=remaining(prior,before,now())):
                print(kind,'already checked',wait.checked,'resume in',round(wait.seconds),'seconds',flush=True)
                return wait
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
            if not verified_search(checks):
                raise ValueError('No verified scholarly source')
            report=dict(checked=state['at'],started=begun,events=state['addedEvents'],entries=state['added'],
                        successful=sum(v['status']=='ok' for v in checks.values()),
                        queried=len(checks),base=base)
        names=changes(cwd,kind)
        changed=substantive(names)
        print(kind,report,'material change',changed,flush=True)
        if changed or kind=='literature':
            mark(cwd,kind,report['checked'],report['events'],report['entries'],checks,home=home,packet=packet)
            if changed and kind=='literature':
                try:helper(cwd,'journal_metrics.py','--if-needed',limit=95)
                except (subprocess.CalledProcessError,subprocess.TimeoutExpired):
                    print('Using the last verified journal table',flush=True)
                helper(cwd,'build.py',limit=300)
                helper(cwd,'validate.py',limit=300)
            # A successful, empty sweep is evidence too. Limit a receipt-only
            # push to the two public logs. Never publish new rows on this path.
            if changed:
                outputs=changes(cwd,kind)
            else:
                if report['events'] or report['entries'] or substantive(changes(cwd,kind)):
                    raise ValueError('Unexpected additions in an unchanged sweep')
                outputs=['data/status.json',PUBLIC_LOG]
            # Every push passes full validation on Pages, including receipts.
            if not dry and not send(cwd,base,kind,outputs):return False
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
            write(receipt,{**report,'published':changed or kind=='literature','changed':changed})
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
            result=inspect(home,kind,force=expedited)
            if not result:
                print(kind,'main changed during review; repeat against new head',flush=True)
                STOP.wait(90);continue
            if isinstance(result,Deferred):
                # This was only a freshness check. The elapsed part of the
                # interval survives a restart, without a paid model batch.
                delay=result.seconds
            else:
                if kind=='literature':READING.set()
                delay=max(1,seconds-(time.monotonic()-start))
            expedited=False
            failed=0
        except Exception as exc:
            failed+=1
            # Do not put credentials, request URLs, or repository data in a log.
            print(kind,iso(now()),'check failed',type(exc).__name__,flush=True)
            delay=min(600,90*2**min(4,failed-1))
        if kind=='literature' and not failed:
            # Count the cooldown from the last actual run, never from a
            # skipped check. New signals cannot postpone a regular deadline.
            deadline=time.monotonic()+delay
            if EXPEDITE.wait(delay) and not STOP.is_set():
                expedited=True
                STOP.wait(max(0,deadline-(INTERVAL-EARLY)-time.monotonic()))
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
             [('events',180),('literature',INTERVAL)]]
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
