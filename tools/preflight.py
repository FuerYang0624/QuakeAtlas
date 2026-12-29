"""Check network access and schemas without changing a live site."""
from update import *
ev=list(jsonlines(DATA/'events.jsonl'))
works=pinned({},Index(ev))
a,w,b,s=run_jobs(ev,works,{},True)
write(CACHE/'preview.json',s)
print('event count',len(a),'works',len(w),'additional',len(b))
