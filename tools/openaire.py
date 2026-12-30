"""Exact-DOI OpenAIRE lookup for missing publisher abstracts.

Only a title-checked edition may supply the abstract of a journal record.
Do not follow document links or expose the description in public data.
"""
from __future__ import annotations
from metadata import doi,fold,get,text
from collections import defaultdict
import re

API='https://api.openaire.eu/search/publications'
BATCH=10

def array(value):
    return value if isinstance(value,list) else [value] if isinstance(value,dict) else []

def descriptions(data,expected):
    envelope=data.get('response') or {}
    total=(envelope.get('header') or {}).get('total',{}).get('$')
    records=array((envelope.get('results') or {}).get('result'))
    if total is None or int(total)<len(records) or (int(total)>0 and not records):
        raise ValueError('Incomplete OpenAIRE metadata response')
    bucket=defaultdict(list)
    for item in records:
        entry=(((item.get('metadata') or {}).get('oaf:entity') or {}).get('oaf:result') or {})
        ids={doi(pid.get('$','')) for pid in array(entry.get('pid')) if pid.get('@classid')=='doi'}
        if len(ids)!=1:continue
        key=next(iter(ids))
        if not key or key not in expected:continue
        valid=fold(expected[key]['title'])
        if not valid or not any(fold(text(v.get('$'))) == valid for v in array(entry.get('title'))):continue
        for val in array(entry.get('description')):
            value=text(val.get('$'))
            if (130<=len(value)<=12500 and len(value.split())>=22 and fold(value)!=valid
                    and not re.search(r'(?i)^(?:this (?:data ?set|correction|erratum)|retraction|supplementary material)|\b(?:retracted|withdrawn)\b',value)):
                bucket[key].append(value)
    return {k:max(values,key=len)for k,values in bucket.items()}

def lookup(works,timeout=24):
    if not works:return {}
    if len(works)>BATCH or not all(doi(k)==k and ',' not in k for k in works):
        raise ValueError('Invalid OpenAIRE DOI batch')
    params={'doi':','.join(works),'format':'json','size':min(20,len(works)*2)}
    return descriptions(get(API,params,timeout=timeout,attempts=1),works)

def supplement(rows,texts):
    for key,value in texts.items():
        rec=rows.get(key)
        if not rec or rec.get('_abstract'):continue
        rec['_abstract']=value
        rec['sources']=sorted(set(rec['sources'])|{'OpenAIRE'})
