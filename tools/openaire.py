"""Exact-DOI OpenAIRE lookup for missing publisher abstracts.

Only a title-checked edition may supply the abstract of a journal record.
Do not follow document links or expose the description in public data.
"""
from __future__ import annotations
from metadata import doi,fold,get,text
from collections import defaultdict
import re

API='https://api.openaire.eu/graph/v4/research-products'
BATCH=10

def array(value):
    return value if isinstance(value,list) else [value] if isinstance(value,dict) else []

def acceptable(value,original):
    return (130<=len(value)<=12500 and len(value.split())>=22 and fold(value)!=original
                    and not re.search(r'(?i)^(?:this (?:data ?set|correction|erratum)|retraction|supplementary material)|\b(?:retracted|withdrawn)\b',value))

def supported(key):
    return bool(key and doi(key)==key and not re.search(r'[,|:!\s]',key))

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
            if acceptable(value,valid):
                bucket[key].append(value)
    return {k:max(values,key=len)for k,values in bucket.items()}

def graph_descriptions(data,expected):
    """Keep only an entire, single-page response and unambiguous editions."""
    header=data.get('header') or {}
    rows=data.get('results')
    if (not isinstance(rows,list) or type(header.get('numFound'))!=int or
            header['numFound']!=len(rows) or header.get('page',1)!=1):
        raise ValueError('Incomplete OpenAIRE Graph response')
    candidates=defaultdict(list)
    for item in rows:
        if item.get('type')!='publication':continue
        pids=[p.get('value') for p in array(item.get('pids')) if p.get('scheme')=='doi']
        keys={doi(v or '') for v in pids}
        if len(keys)!=1:continue
        key=next(iter(keys))
        if not key or key not in expected:continue
        original=fold(expected[key]['title'])
        if not original or original!=fold(text(item.get('mainTitle'))):continue
        abstracts=item.get('descriptions')
        if not isinstance(abstracts,list):continue
        for raw in abstracts:
            if not isinstance(raw,str):continue
            value=text(raw)
            if acceptable(value,original):candidates[key].append(value)
    return {k:max(values,key=len) for k,values in candidates.items()}

def lookup(works,timeout=20):
    if not works:return {}
    if len(works)>BATCH or not all(map(supported,works)):
        raise ValueError('Invalid OpenAIRE DOI batch')
    params={'filter':'type:publication,pid:'+'|'.join(works),'pageSize':BATCH*2,
            'select':'id,type,mainTitle,pids,descriptions'}
    return graph_descriptions(get(API,params,timeout=timeout,attempts=2),works)

def supplement(rows,texts):
    for key,value in texts.items():
        rec=rows.get(key)
        if not rec or rec.get('_abstract'):continue
        rec['_abstract']=value
        rec['sources']=sorted(set(rec['sources'])|{'OpenAIRE'})
