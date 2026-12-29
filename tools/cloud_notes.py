"""Optional CPU inference on a hosted runner. Only the new public citation is model input."""
from __future__ import annotations
from notes import *
import subprocess, socket, tempfile, tarfile
from contextlib import contextmanager
ENGINE=('https://github.com/ggml-org/llama.cpp/releases/download/b13792/llama-b13792-bin-ubuntu-x64.tar.gz','7529fb6e7737c5cabea88703ca02d604482d3557c81c079ae6a5c9054fac32b5')
MODEL=('https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/bc640142c66e1fdd12af0bd68f40445458f3869b/Qwen3-4B-Q4_K_M.gguf','7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5')
def checked(item,name):
    remote,digest=item
    folder=CACHE/'models';folder.mkdir(parents=True,exist_ok=True)
    target=folder/name
    def ok():
        if not target.is_file():return False
        with target.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()==digest
    if not ok():
        subprocess.run(['curl','-fsSL','--retry','1','--proto','=https','--proto-redir','=https','--max-time','180',remote,'-o',str(target)],check=True)
        if not ok():raise ValueError('model or runtime checksum')
    return target.resolve()
def task(p,gloss):
    """Ask for missing fields only. A title-only pass never receives the abstract."""
    if p.get('zh') or not p.get('_abstract'):
        return 'title',repair_prompt(p,'title',gloss),146
    if p.get('translation') or p.get('publisherTitle'):
        return 'abstract',repair_prompt(p,'abstract',gloss),215
    return 'new',prompt(p,gloss),305

def validated(p,mode,raw):
    if not isinstance(raw,str):return {}
    raw=re.sub(r'<think>.*?</think>','',raw,flags=re.S).strip()
    if not raw or raw.startswith('<think>'):return {}
    if mode=='abstract':raw='未译\n'+raw
    if mode=='title':raw=raw.splitlines()[0]
    result=clean_output(raw,p,'Qwen3-4B')
    if mode=='abstract':result.pop('translation',None)
    if mode=='title':
        result.pop('zh',None)
        result.pop('en',None)
    return result if ('zh'in result or 'translation'in result)else {}

def close_choice(p,mode,choice):
    """A token limit may leave a plausible sentence fragment. Never publish that fragment."""
    raw=choice.get('message',{}).get('content','')
    if not isinstance(raw,str) or not raw.strip():return {}
    reason=choice.get('finish_reason')
    if reason=='stop':return validated(p,mode,raw)
    if reason=='length' and mode=='new' and '\n' in raw.strip():
        return validated(p,'title',raw)
    return {}

@contextmanager
def server():
    engine=checked(ENGINE,'server.tar.gz')
    model=checked(MODEL,'model.gguf')
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(engine,'r:gz')as archive:archive.extractall(tmp,filter='data')
        bin=next(Path(tmp).rglob('llama-server'))
        with socket.socket()as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
        proc=subprocess.Popen([str(bin),'-m',str(model),'--host','127.0.0.1','--port',str(port),
            '-t',str(min(4,os.cpu_count()or 2)),'-c','4096','-ngl','0','-np','1','--jinja','--reasoning','off'],
            cwd=tmp,env={'LD_LIBRARY_PATH':str(bin.parent),'PATH':'/usr/bin:/bin','HOME':tmp},stdout=subprocess.DEVNULL,
            stderr=(CACHE/'model.log').open('w'))
        root='http://127.0.0.1:'+str(port)
        client=req.build_opener(req.ProxyHandler({}))
        try:
            for _ in range(100):
                if proc.poll() is not None:raise RuntimeError('runner terminated')
                try:
                    with client.open(root+'/health',timeout=2) as r:
                        if r.status==200:break
                except OSError:time.sleep(.5)
            else:raise TimeoutError('startup timeout')
            def generate(p,gloss):
                mode,messages,tokens=task(p,gloss)
                params=dict(messages=messages,temperature=0,max_tokens=tokens,
                    chat_template_kwargs={'enable_thinking':False},stream=False)
                call=req.Request(root+'/v1/chat/completions',data=pack(params).encode(),headers={'Content-Type':'application/json'})
                with client.open(call,timeout=95)as r:response=json.load(r)
                choice=response['choices'][0]
                result=close_choice(p,mode,choice)
                print('Reader',mode,'finish',choice.get('finish_reason','?'),'validated',
                      '+'.join(k for k in ('translation','zh','en')if k in result)or'none',flush=True)
                return result
            yield generate
        finally:
            proc.terminate()
            try:proc.wait(timeout=8)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
def enrich(works,added,events,limit):
    ix=guide(events)
    new=set(added)
    def rank(p):
        active=bool(new.intersection([p['id']]))
        return (not active,p['kind'] not in ('article','preprint'),not p.get('_abstract'),
          not set(p['tags'][:2]).intersection(('tsunami','geodesy','rupture','source','bp','waveform')),p['id'])
    todo=sorted((p for p in works.values() if p['kind'] in ('article','preprint','report','data') and
      p.get('model')!='整理' and (not p.get('translation')or (p.get('_abstract')and not p.get('zh'))) and
      (p['id']in new or p.get('_abstract'))),key=rank)[:min(16,limit)]
    count=0;attempts=0
    if todo:
        with server()as run:
            start=time.monotonic()
            for p in todo:
                if time.monotonic()-start>245:break
                attempts+=1
                try:n=run(p,glossary(p,ix))
                except (TimeoutError,KeyError,ValueError,OSError):continue
                if not n:continue
                if 'translation'in p:n.pop('translation',None)
                p.update(n)
                count+=int('en'in n or 'translation'in n)
    print('Bilingual notes',count,'of',attempts,flush=True)
    return dict(at=iso(now()),state='ok' if count or not attempts else 'skipped',completed=count,attempted=attempts)

if __name__=='__main__':
    sample={'id':'preview','events':[3387],'title':'Testing candidate fault planes with near-field geodetic measurements',
        '_abstract':'We compare ground displacement simulations on two nodal planes. The two models predict opposite signs of vertical motion at the nearest station. Observations would be needed to determine which fault plane is more likely.'}
    with server() as run:
        result=run(sample,'')
        print(pack(result))
        if not result:raise RuntimeError('No validated text')
