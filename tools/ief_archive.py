"""Optional historical research-bulletin backfill. Respectful single requests to the public archive."""
from china import *
from catalogue import jsonlines
from intake import FOCUS

def archive():
    folder=CACHE/'harvest'/'ief';folder.mkdir(parents=True,exist_ok=True)
    known={p['id'] for p in jsonlines(CACHE/'candidates.jsonl')}
    links={};failures=0
    for page in range(0,80):
        route=IEF if not page else url.urljoin(IEF,'index_'+str(page)+'.html')
        index=folder/('index-'+str(page)+'.json')
        if index.exists():
            part=read(index)
        else:
            time.sleep(4)
            try:
                body=get(route,text=True,timeout=25,attempts=1)
                part=dict(items=institutional_list(body),last=not re.search('index_'+str(page+1)+r'\.html',body))
                write(index,part)
                failures=0
            except RateLimited:break
            except (OSError,ValueError) as e:
                failures+=1
                print(page,type(e).__name__,flush=True)
                if failures>=2:break
                continue
        links.update(part['items'])
        print('archive',page,len(links),flush=True)
        if part['last']:break
    failures=0
    for address,title in links.items():
        key='ief-'+address.split('/')[-1].split('.')[0]
        out=folder/(key+'.json')
        if key in known or out.exists():continue
        if not re.fullmatch(r'https://www\.ief\.ac\.cn/kydts/info/20[1-3]\d/\d{4,8}\.html',address):continue
        time.sleep(4)
        try:
            p=institute(address,get(address,text=True,timeout=23,attempts=1))
            if p and FOCUS.search(p['title']):
                write(out,p)
                print(key,p['date'],p['title'][:38],flush=True)
            failures=0
        except RateLimited:break
        except (OSError,ValueError) as e:
            failures+=1;print(key,type(e).__name__,flush=True)
            if failures>=3:break
if __name__=='__main__':archive()
