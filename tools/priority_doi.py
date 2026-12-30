"""A single DOI lookup requested by a maintainer, never a forced association."""
import os,re
import scope_filter
from urllib.parse import quote
from urllib.error import HTTPError
from metadata import doi,openalex,oa_alerts,datacite,crossref,crossref_alerts
from fetch import RateLimited,get
from supplement import lookup

def parse(value):
    if not value.strip():return ''
    k=doi(value)
    # A DOI is data, not a location. Never send an arbitrary link to a fetcher.
    if not re.fullmatch(r'10\.\d{4,9}/[a-z0-9][-._a-z0-9()/+]{0,184}',k) or any(w in ('','.','..')for w in k.split('/')):
        raise ValueError('需要一个 DOI 或 https://doi.org/ 链接，不能带查询参数。')
    return k

def request(k,tasks):
    """Prioritise registration-agency data, including an exact key check."""
    if not k:return []
    path=quote(k,safe='/')
    result=[]
    def limited(names):
        return any('HTTP 429' in tasks[n].problems for n in names if n in tasks)
    for name,domain in [('cr','https://api.crossref.org/works/'),('dc','https://api.datacite.org/dois/')]:
        if limited(('earth','cr','rotate','venues') if name=='cr' else ('dc',)):continue
        try:
            obj=get(domain+path,timeout=18,attempts=1,size=3_000_000)
            if name=='cr':
                data=obj['message']
                if doi(data['DOI'])!=k:raise ValueError('Crossref returned a different DOI')
                tasks[name].notices.update(crossref_alerts(data))
                p=crossref(data)
            else:
                data=obj['data']
                if doi(data['attributes']['doi'])!=k:raise ValueError('DataCite returned a different DOI')
                p=datacite(data)
            if p and p.get('id')==k:
                result.append(p)
                break
        except RateLimited as e:tasks[name].issue(e)
        except HTTPError as e:
            if e.code!=404:print('DOI lookup',name,'HTTP',e.code,flush=True)
        except (KeyError,TypeError,ValueError,OSError,TimeoutError)as e:
            print('DOI lookup',name,type(e).__name__,flush=True)
    if not limited(('oa','core','thematic','domestic')) and not any(p.get('_abstract') for p in result):
        try:
            for raw in lookup([k],timeout=18):
                if doi(raw.get('doi'))!=k:continue
                tasks['oa'].notices.update(oa_alerts(raw))
                p=openalex(raw)
                if p and p.get('id')==k:result.append(p)
        except RateLimited as e:tasks['oa'].issue(e)
        except (KeyError,TypeError,ValueError,OSError,TimeoutError)as e:
            print('DOI lookup oa',type(e).__name__,flush=True)
    return result

def report(k,records,old,works,withdrawn):
    if not k:return
    if k in withdrawn:status='已撤回或撤稿，未展示'
    elif k in works:status='本库已有记录' if k in old else '已收录'
    elif records and all(scope_filter.reason(p) for p in records):status='已查到题录，尚无足够证据纳入地学研究范围'
    elif records:status='查到题录，尚未确认震例关联或版本已合并'
    else:status='此次未取得可用题录，未强制收录'
    msg=f'**DOI 核查**　`{k}`　{status}'
    if k in works:
        msg+='　'+(' · '.join('QA-%05d'%i for i in works[k]['events'][:10]) or '专题研究 · 未指定震例')
    msg+=f'　有效来源记录 {len(records)} 条'
    print(msg,flush=True)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as f:print(msg,file=f)
