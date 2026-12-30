"""Use ISC as a DOI finder, then independently verify place, date or magnitude.

The ISC Bibliography can cite a sequence, a catalogue sample, or an impact
study. Membership alone is never a positive science or event decision.
"""
from __future__ import annotations
from collections import defaultdict
import re,time
from associate import EXCLUDE,explicit_dates,matchesmag,mags,fold
from metadata import doi,crossref,crossref_alerts
from fetch import get,read,CONFIG
import scope_filter as scope

LABEL='ISC 书目'
IDENTIFY=re.compile(r'\b(?:earth ?quakes?|main ?shocks?|after ?shocks?|foreshocks?|tsunamis?|seismic sequence|ruptures?|coseismic|co seismic|postseismic|afterslip|doublet|strong motion)\b|地震|余震|主震|同震|发震|海啸|破裂|震后|海嘯|断层滑动|震源')
NOT_STUDY=re.compile(r'\b(?:hypothetical|scenarios?|news|editorial|obituary|memorial|interview|lessons? (?:from|learned)|brief (?:report|note) on the impact|comment(?:s|ary)?|errat(?:a|um)|corrigendum|addendum|reply|statement|bibliometric\w*|education|toll|what we know|perspectives? on|overview of the impact)\b|编者按|序言|社论|撤稿|灾后重建|震后重建|灾害应急|伤亡|演练|科普')
NEWS=re.compile(r'^10\.1038/(?:d41586-|\d{5,7}[a-z]$)|^10\.1126/science\.(?:a[a-z]{2}\d{4}\.news|news)')
def references(events,origins):
    byid={ev['isc']['id']:ev['id']for ev in events if ev.get('isc')}
    per=defaultdict(set)
    for rec in origins:
        n=byid.get(rec['id'])
        if n is None:continue
        for k in rec['dois']:per[k].add(n)
    return {k:sorted(v)for k,v in per.items()}

def corroborate(p,index,candidates):
    key=p.get('id','')
    if (not candidates or p.get('kind')!='article' or not doi(key)
            or NEWS.search(key) or len(candidates)>6 or key in index.context_only
            or key in index.associations or scope.reason(p)):return {}
    title=p['title']
    t=fold(title)
    if EXCLUDE.search(title) or NOT_STUDY.search(t) or not IDENTIFY.search(t):return {}
    dates=explicit_dates(title)
    years=set(re.findall(r'(?<!\d)(?:1[789]\d\d|20\d\d)(?!\d)',title))
    mag=mags(title)
    names=list(index.candidates(t))
    out={}
    for n in candidates:
        event=index.e.get(n)
        if not event or not event.get('isc'):continue
        days=index.days[n]
        year=event['t'][:4]
        if p['date']<min(days)[:len(p['date'])]:continue
        if dates and not set(days).intersection(dates):continue
        if years and year not in years:continue
        if mag and not matchesmag(event,mag):continue
        # Require an independent signal, not just the paper's publication year.
        specific=any(index.byname[name].get(n)=='specific' for name in names)
        place=any(n in index.byname[name] for name in names)
        # Exclude a different named study in the same region.
        if any(index.byname[name].get(i)=='specific' and i not in candidates
               for name in names for i in index.byname[name]) and not specific:continue
        if dates and (place or mag or len(candidates)==1):
            reason='日期'
        elif year in years and (place or mag) and (len(years)==1 or len(candidates)==1 and specific):
            reason='年份及'+('地点' if place else '震级')
        elif specific and (mag or len(candidates)==1 and int(p['date'][:4])-int(year)<=5):
            reason='震名'
        else:continue
        out[n]=LABEL+' · '+reason
    return out

def queue(current,previous,events,known,withdrawn):
    """A FIFO stores only missing DOI->ISC ID pairs, never titles or abstracts."""
    blocked=set(known)|set(withdrawn)|set(read(CONFIG/'exclude.json',{}))|set(read(CONFIG/'mirrors.json',{}))
    valid={v['id']:v['isc']['id']for v in events if v.get('isc')}
    back={v:k for k,v in valid.items()}
    grouped={}
    for k,ids in previous.items():
        if k in blocked or not doi(k):continue
        ids=[i for i in ids if i in back]
        if ids:grouped[k]=ids
    for k,v in current.items():
        if (k not in blocked and k not in grouped and len(v)<=6 and doi(k) and
                not re.search(r'[,|#&:]',k) and not NEWS.search(k)):
            grouped[k]=[valid[i] for i in v if i in valid]
    return {k:ids for k,ids in grouped.items()if ids}

def request(probe,pending,events,endpoint,fields,blocked):
    if not pending:
        probe.accept([])
        return [],{}
    if blocked:
        probe.deferred=True
        return [],{}
    keys=[];amount=0
    for key in pending:
        if re.search(r'[,|#&:]',key):continue
        if len(keys)>=38 or amount+len(key)>1450:break
        keys.append(key)
        amount+=len(key)+6
    if not keys:
        probe.deferred=True
        return [],{}
    params={'filter':','.join('doi:'+k for k in keys),'rows':len(keys),'select':fields}
    time.sleep(2.1)
    msg=get(endpoint,params,timeout=25,attempts=1)['message']
    if msg['total-results']!=len(msg['items']):raise ValueError('Incomplete DOI batch')
    rows=[]
    for raw in msg['items']:
        if doi(raw.get('DOI'))not in keys:raise ValueError('Unrequested DOI')
        probe.notices.update(crossref_alerts(raw))
        item=crossref(raw)
        if item:rows.append(item)
    byid={ev['isc']['id']:ev['id']for ev in events if ev.get('isc')}
    positions={k:[byid[x] for x in pending[k]if x in byid]for k in keys}
    for k in keys:pending.pop(k,None)
    probe.accept(rows,len(msg['items']))
    return rows,positions
