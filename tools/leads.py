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

def instrument_data(p):
    """A measured geodetic product, not an earthquake assignment."""
    if p.get('kind')!='data':return False
    t=scope_filter.norm(scope_filter.positive_methods(p.get('title','')))
    if GENERIC.search(t) or re.search(r'\b(?:urban|land subsidence|subsidence|glacier\w*|flood\w*|mining|volcan\w*|canopy|water level\w*|irrigation|buildings?|crop\w*)\b|地面沉降|矿区|建筑|冰川|水位|洪水|作物|林地|火山',t):return False
    return bool(re.search(r'(?<![a-z])(?:d?insar|nisar|gnss|gps|sar interferometry)(?![a-z])|雷达干涉',t)
                and re.search(r'\b(?:displacements?|offsets?|deformation|interferograms?|interferometry|surface motion)\b|位移|形变|偏移量|形变量|干涉图',t))

def consider(buffer,p,event):
    """A yearless paper can be useful as a lead only if it still concerns an event."""
    product=instrument_data(p)
    if p.get('basis')in ('seen','registered') or not valid_date(p.get('date')):return
    if product:
        if event['t'][:4] not in p['title'] or p['date']<event['t'][:len(p['date'])]:return
    elif p.get('kind')not in ('article','preprint'):return
    key=p.get('id','')
    if not doi(key) or len(p.get('title',''))<12:return
    if not product and (not EVENT.search(p['title']) or GENERIC.search(p['title'])):return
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
