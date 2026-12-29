"""Unconfirmed regional hits for manual checking, never part of published counts or feeds."""
from __future__ import annotations
from collections import defaultdict
import scope_filter
import re
from catalogue import DATA,CONFIG,jsonlines
from metadata import doi,fold,read,valid_date

PATH=DATA/'leads.jsonl'
FIELDS=('id','kind','date','title','journal')
EVENT=re.compile(r'\b(?:earth[ -]?quakes?|aftershocks?|co[- ]?seismic|post[- ]?seismic|ruptures?|tsunamis?|depremleri|gempa|terremoto)\b|地震|余震|海啸|同震|震后|地表破裂|津波',re.I)
GENERIC=re.compile(r'prediction|forecasting|scenarios?|prehistoric|pala?eo|holocene|[1][6789]\d{2}\b|hazard (?:maps?|assessment)|historical|preparedness|probabilistic|susceptibility|microzonation|ancient|drill|prospective|震前预测|危险性|古地震|历史地震|演练',re.I)

def consider(buffer,p,event):
    """A yearless paper can be useful as a lead only if it still concerns an event."""
    if p.get('kind')not in ('article','preprint') or p.get('basis')in ('seen','registered'):return
    key=p.get('id','')
    if not doi(key) or len(p.get('title',''))<12 or not valid_date(p.get('date')):return
    if not EVENT.search(p['title']) or GENERIC.search(p['title']):return
    if not event.get('id') or event['id']<0 or p['date'][:4]<event['t'][:4]:return
    if int(p['date'][:4])-int(event['t'][:4])>4:return
    if key not in buffer:
        buffer[key]={**{k:p.get(k,'')for k in FIELDS},'events':[]}
    if event['id'] not in buffer[key]['events']:buffer[key]['events'].append(event['id'])

def due(rows,works,limit=20):
    """Rotate the longest-unchecked DOIs inside the existing OpenAlex budget."""
    pending=(p for p in rows if p['id'] not in works and doi(p['id']) and not any(c in p['id']for c in '|:,'))
    return [p['id']for p in sorted(pending,key=lambda p:(p.get('checkedAt',''),p['id']))[:limit]]

def available(incoming,works,events,withdrawn,previous=None,checked=None):
    items={p['id']:p for p in (jsonlines(PATH)if previous is None and PATH.exists()else previous or [])}
    dates={k:v.get("checkedAt")for k,v in items.items()}
    items.update(incoming)
    excluded=set(works)|set(read(CONFIG/'mirrors.json',{}))|set(read(CONFIG/'exclude.json',{}))|set(withdrawn)
    titles={fold(p['title']) for p in works.values()}
    event_ids={e['id']for e in events}
    grouped=set()
    for key in sorted(items):
        p=items[key]
        if key in excluded or not doi(key) or not valid_date(p.get('date')):continue
        # Keep geographically plausible, as-yet unclassified DOIs in the
        # internal recheck queue. Only positive Earth evidence is shown.
        if scope_filter.reason(p) not in ('','unconfirmed'):continue
        label=fold(p['title'])
        if label in titles or label in grouped:continue
        ns=sorted(set(p['events'])&event_ids)
        if not ns or len(ns)>2:continue
        grouped.add(label)
        result={**{k:p.get(k,'')for k in FIELDS},'events':ns}
        stamp=(checked or {}).get(key) or dates.get(key)
        if stamp:result['checkedAt']=stamp
        yield result

def by_event(works,events,withdrawn):
    rows=defaultdict(list)
    for p in available({},works,events,withdrawn):
        if scope_filter.reason(p):continue
        for e in p['events']:rows[e].append({k:v for k,v in p.items()if k!='events'})
    for v in rows.values():v.sort(key=lambda p:p['date'],reverse=True)
    return rows
