"""Secondary journal index for multidisciplinary and data papers.

Search title and abstract; confirm the journal using a registered ISSN. This is
not a general medicine feed. Never store upstream abstracts in published data.
"""
from __future__ import annotations
import re,time
from metadata import doi,record
from fetch import CONFIG,get,now,timedelta,RateLimited,err
API='https://www.ebi.ac.uk/europepmc/webservices/rest/search'
CORE={
    'Proceedings of the National Academy of Sciences','PNAS Nexus',
    'Nature','Nature Communications','Nature Geoscience','Nature Reviews Earth & Environment',
    'Science','Science Advances','Scientific Reports','Scientific Data',
    'Communications Earth & Environment','Science Bulletin','Data in Brief','Earth System Science Data',
    'Geophysical Research Letters','Earth and Planetary Science Letters',
    'Geophysical Journal International','Bulletin of the Seismological Society of America',
    'Seismological Research Letters','Journal of Geophysical Research: Solid Earth',
}
BY_ISSN={k:title for line in (CONFIG/'journals.tsv').read_text(encoding='utf-8').splitlines()
         if line and not line.startswith('#')for title,keys in [line.split('\t')] for k in keys.split()}
SELECT=set(BY_ISSN.values())
TOPICS=('earthquake*','tsunami*','aftershock*','foreshock*','seismogen*','seismolog*','seismicit*',
        'coseismic*','postseismic*','interseismic*','megathrust*','subduction','paleoseism*','afterslip',
        'geodetic','seismogeod*','tsunamigenic','seismogram*','tectonic*','InSAR','seafloor displacement',
        'crustal deformation','crustal strain','fault slip','fault friction','slow slip','fault rupture',
        'seismic rupture','source time function','ground shaking','seismic hazard','seismic moment',
        'waveform inversion','moment tensor','plate boundary','tectonic tremor','seismic waves',
        'seismic source','dynamic rupture','frictional slip','stick slip','stress drop','seismic cycle',
        'mainshock*','seismogeodetic','teleseismic','elastogravity','geodesy','receiver function',
        'seismic attenuation','seismic tomography','seismic array','seismic interferometry',
        'seismic sensing','seismic normal modes','seismic reflector','seismic velocity',
        'seismic imaging','seismic anisotropy','fault stability','deep tremor','fault zone','GNSS',
        'seismometer*','seismometry','rupture propagation','deep earthquakes','earth tremor',
        'seismic*','seismology','lithosphere','Rayleigh wave','rock friction','undersea cable',
        'backprojection','back projection','seafloor geodesy','interferometric synthetic aperture radar')
NO_PAPER={'news','comment','retracted publication','retraction of publication','published erratum',
          'correction','article-commentary','editorial','expression of concern','biography',
          'letter to the editor','interview','obituary','preprint'}
def periodical(v):
    obj=(v.get('journalInfo') or {}).get('journal') or {}
    journals={BY_ISSN[c] for key in ('issn','essn') if (c:=str(obj.get(key) or '').upper()) in BY_ISSN}
    return next(iter(journals)) if len(journals)==1 else ''

def types(v):
    return {str(t).strip().casefold() for t in (v.get('pubTypeList')or{}).get('pubType',[])}

def retracted(v):
    return v.get('isRetracted') in (True,'Y') or 'retracted publication' in types(v)

def convert(v):
    k=doi(v.get('doi'));journal=periodical(v)
    if not (k and journal) or NO_PAPER&types(v) or retracted(v):return
    authors=[]
    for r in (v.get('authorList') or {}).get('author',[]):
        authors.append(r.get('fullName') or r.get('collectiveName') or
                       ' '.join(t for t in [r.get('firstName'),r.get('lastName')] if t))
    if not any(authors):authors=[part.strip('. ') for part in (v.get('authorString')or'').split(',')]
    return record('Europe PMC',k,'article',(v.get('title') or '').rstrip('.'),authors,journal,
                  v.get('firstPublicationDate') or v.get('pubYear'),'published',v.get('abstractText'))

def batches():
    # Keep the established journals first. Do not split print and online
    # ISSNs for one journal or rely on the first page of a long OR query.
    yield sorted(k for k,v in BY_ISSN.items() if v in CORE)
    others=sorted(SELECT-CORE)
    for i in range(0,len(others),32):
        group=set(others[i:i+32])
        yield sorted(k for k,v in BY_ISSN.items() if v in group)

def expression(start,through,changed,issns=None):
    period=f'[{start} TO {through}]'
    dates=['FIRST_IDATE','FIRST_PDATE']+(['UPDATE_DATE']if changed else [])
    term=' OR '.join('"'+k+'"' if ' ' in k else k for k in TOPICS)
    return '('+' OR '.join(f'ISSN:{k}'for k in sorted(issns or BY_ISSN))+') AND ('+' OR '.join(
        f'{k}:{period}' for k in dates)+') AND TITLE_ABS:('+term+')'

def monitor(probe,deep=False):
    end=now().date().isoformat()
    start=time.monotonic()
    for i,group in enumerate(batches()):
        if i:time.sleep(1.5)
        if time.monotonic()-start>=100:
            probe.issue('transfer budget');return
        try:
            _group(probe,expression(probe.start(6),end,deep,group),start)
        except RateLimited:
            raise
        except err.HTTPError as exc:
            if exc.code<500:raise
            probe.issue(exc)
        except (TimeoutError,OSError) as exc:
            # A gateway failure in one ISSN block must not erase the other
            # blocks. Probe.status keeps the prior successful date for replay.
            probe.issue(exc)

def _group(probe,q,start):
    cursor='*';seen=set();total=None;used=set()
    for _ in range(8):
        if time.monotonic()-start>=100:probe.issue('transfer budget');break
        used.add(cursor)
        # Retry this cursor only. Never fold a truncated page into a completed
        # coverage window or retry rate limits or access failures.
        params=dict(query=q,format='json',resultType='core',pageSize=100,cursorMark=cursor)
        try:
            page=get(API,params,attempts=1,timeout=20,size=12000000)
        except (OSError,ValueError) as exc:
            if isinstance(exc,err.HTTPError) and exc.code<500:raise
            if time.monotonic()-start>=78:raise
            time.sleep(2.5)
            page=get(API,params,attempts=1,timeout=20,size=12000000)
        count=int(page['hitCount'])
        if total is not None and total!=count:
            probe.issue('changed article count');return
        total=count
        raw=page['resultList']['result']
        before=len(seen)
        distinct=[]
        for v in raw:
            uid=(v.get('source'),v.get('id'))
            if not all(uid) or uid in seen:continue
            seen.add(uid)
            distinct.append(v)
            # A notice concerning some other paper is not a withdrawal of
            # that paper. Only the record's own DOI and explicit flag qualify.
            if retracted(v) and periodical(v) and (key:=doi(v.get('doi'))):
                probe.notices[key]={'source':'Europe PMC'}
        probe.accept([convert(p)for p in distinct],len(raw))
        if len(seen)>total:
            probe.issue('inconsistent article count');return
        if len(seen)==total:return
        nxt=page.get('nextCursorMark')
        if not nxt or nxt in used or len(seen)==before:
            probe.issue('incomplete page');break
        cursor=nxt
        time.sleep(1.5)
    else:probe.issue('page limit')
