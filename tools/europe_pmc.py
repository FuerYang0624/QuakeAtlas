"""Secondary journal index for multidisciplinary and data papers.

Search title and abstract; confirm the journal using a registered ISSN. This is
not a general medicine feed. Never store upstream abstracts in published data.
"""
from __future__ import annotations
import re,time
from metadata import doi,record
from fetch import CONFIG,get,now,timedelta
API='https://www.ebi.ac.uk/europepmc/webservices/rest/search'
SELECT={
    'Proceedings of the National Academy of Sciences','PNAS Nexus',
    'Nature','Nature Communications','Nature Geoscience','Nature Reviews Earth & Environment',
    'Science','Science Advances','Scientific Reports','Scientific Data',
    'Communications Earth & Environment','Science Bulletin','Data in Brief','Earth System Science Data',
    'Geophysical Research Letters','Earth and Planetary Science Letters',
    'Geophysical Journal International','Bulletin of the Seismological Society of America',
    'Seismological Research Letters','Journal of Geophysical Research: Solid Earth',
}
BY_ISSN={k:title for line in (CONFIG/'journals.tsv').read_text(encoding='utf-8').splitlines()
         if line and not line.startswith('#')for title,keys in [line.split('\t')] if title in SELECT for k in keys.split()}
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
        'seismic imaging','seismic anisotropy','fault stability','deep tremor','fault zone','GNSS')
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

def expression(start,through,changed):
    period=f'[{start} TO {through}]'
    dates=['FIRST_IDATE','FIRST_PDATE']+(['UPDATE_DATE']if changed else [])
    term=' OR '.join('"'+k+'"' if ' ' in k else k for k in TOPICS)
    return '('+' OR '.join(f'ISSN:{k}'for k in sorted(BY_ISSN))+') AND ('+' OR '.join(
        f'{k}:{period}' for k in dates)+') AND TITLE_ABS:('+term+')'

def monitor(probe,deep=False):
    end=now().date().isoformat()
    q=expression(probe.start(6),end,deep)
    cursor='*';seen=set();start=time.monotonic()
    for _ in range(6):
        if time.monotonic()-start>=70:probe.issue('transfer budget');break
        page=get(API,dict(query=q,format='json',resultType='core',pageSize=100,cursorMark=cursor),
                 attempts=2,timeout=22,size=12000000)
        total=int(page['hitCount'])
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
        if len(seen)>=total:return
        nxt=page.get('nextCursorMark')
        if not nxt or nxt==cursor or len(seen)==before:
            probe.issue('incomplete page');break
        cursor=nxt
        time.sleep(1.5)
    else:probe.issue('page limit')
