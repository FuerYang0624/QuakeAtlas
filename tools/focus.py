"""Optional maintainer action. Never import coordinates or event dates from free text."""
import json
import re

from catalogue import cases, present, solution
from fetch import CONFIG, USGS, get, read, write
from sweeps import label_list, query_name

WATCH=CONFIG/'watch.json'

def identifier(value):
    value=value.strip()
    match=re.fullmatch(r'https://earthquake\.usgs\.gov/earthquakes/eventpage/([a-zA-Z0-9_.-]{3,50})(?:/[a-zA-Z0-9_/-]*)?',value)
    key=match[1] if match else value
    if not re.fullmatch(r'[a-zA-Z0-9_.:-]{3,74}',key):
        raise ValueError('请输入 QA 编号、台网事件 ID 或 USGS 震例页链接。')
    return key

def select(pool,value):
    key=identifier(value)
    qa=re.fullmatch(r'qa-?(\d{1,8})',key,re.I)
    if qa:
        target=next((e for e in pool.events if e.get('id')==int(qa[1])),None)
        if not target:raise ValueError('没有找到对应的 QA 编号。')
        return target
    hits=[event for (_,code),event in pool.ids.items() if code==key]
    if hits and all(e is hits[0] for e in hits):return hits[0]
    if hits or not re.fullmatch(r'[a-z]{2}[a-z0-9]{5,32}',key):
        raise ValueError('没有唯一对应的机构记录。可使用 USGS 事件编号。')
    # Only the identifier is sent, always to the same FDSN endpoint.
    row=get(USGS,{'eventid':key,'format':'geojson'},timeout=26,attempts=2)
    if not row or row.get('id')!=key or row.get('type')!='Feature' or not solution('usgs',row):
        raise ValueError('请核对 USGS 现用事件编号及地震类型，仅接受 2000 年以来的地震。')
    pool.add('usgs',[row])
    return pool.ids['usgs',key]

def prepare(pool,target,place='',watch=None):
    """Admit one verified event and prepare a duplicate-free rotation and first query."""
    if watch is None:watch=read(WATCH,[])
    if not target.get('id'):
        target['id']=max((e.get('id',0) for e in pool.events),default=0)+1
    target.update(present(target['solutions']))
    keys=[s['id'] for s in target['solutions'].values()]
    previous=next(((k,v)for k,v in watch if k in keys),None)
    custom=next((c for c in cases() if c['id'] in keys),{})
    if place:
        # A search hint only. Never count a match solely on its strength.
        if not 2<=len(place)<=58 or not any(x.isalpha()for x in place) or not all(x.isalpha() or x in " -.·'’" for x in place):
            raise ValueError('检索词请只填一个中英文地名，无需年份或震级。')
        clue=place
    elif previous:clue=previous[1]
    else:
        labels=label_list(target,{target['id']:custom})
        if not labels:raise ValueError('此震例缺少具体地名，请另填检索词。')
        clue=labels[0]
    updated=[list(v)for v in watch]
    if not any(k in keys and v.casefold()==clue.casefold() for k,v in watch):
        updated.append([previous[0] if previous else custom.get('id',keys[0]),clue])
    year=target['t'][:4]
    return (query_name(clue,year),year+'-01-01',target['id']),updated

def commit(rows):
    if rows!=read(WATCH,[]):
        write(WATCH,'[\n'+',\n'.join('  '+json.dumps(v,ensure_ascii=False)for v in rows)+'\n]')
