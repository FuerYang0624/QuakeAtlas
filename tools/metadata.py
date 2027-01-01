"""Converters for public work metadata. No PDFs or source abstracts in the public database."""
from __future__ import annotations
from fetch import *
import re, html, unicodedata, hashlib
from xml.etree import ElementTree as xml

BAD=re.compile(r'^(?:erratum|addendum|retraction|correction (to|for)|author correction|publisher correction|retracted[ :]|interactive comment|review of (?:the )?(?:manuscript|paper (?:no\.?|entitled|titled)|book[s]?\b|preprint|submission|article (?:entitled|titled)|[“"‘]|egusphere-|se-\d{4}-|nhess-\d{4}-|https?://)|book reviews?\b|supplementary (?:material|information|figure)|supporting (?:information|material)|additional file|editorial(?:$|[\s.:：—-])|foreword\b|withdrawn\b|withdrawal\s*[:：–—-]|notice of retraction|retraction notice|correction notice|\[corrected\s*[-–—]\s*claims withdrawn|correction[:：]|preface[ :]|reviewer|referee|response to review|reply to|勘误|更正|撤稿)|\b(?:peer review|supplementary material|corrigendum|erratum|retracted|withdrawn manuscript|interactive comment)\b',re.I)
PREPRINTS={'10.36227/techrxiv.':'TechRxiv','10.33774/coe-':'Cambridge Open Engage','10.31223/':'EarthArXiv','10.22541/essoar.':'ESS Open Archive','10.1002/essoar.':'ESS Open Archive','10.22541/':'Authorea','10.5194/egusphere-':'EGUsphere','10.5194/':'Copernicus Discussions','10.21203/':'Research Square','10.2139/':'SSRN','10.20944/':'Preprints.org','10.31219/':'OSF Preprints','10.31224/':'engrXiv','10.48550/arxiv.':'arXiv','10.26434/':'ChemRxiv','10.1101/':'bioRxiv / medRxiv','10.35542/':'EdArXiv','10.5281/zenodo.':'Zenodo','10.22541/au.':'Authorea'}
def text(s,limit=16000,*,title=False):
    if not s:return ''
    if isinstance(s,list):return text(s[0],limit,title=title)
    x=re.sub(r'<\?Pub\s+_newline\s*\?>','',str(s)[:limit*3],flags=re.I)
    for _ in range(3):
        if '&' not in x:break
        x=html.unescape(x)
    x=re.sub(r'</?(?:jats:)?(?:div|p|br|sec|title|abstract|section|li)\b[^>]*>',' ',x,flags=re.I)
    x=re.sub(r'</?[a-zA-Z][a-zA-Z0-9:.-]{0,25}\b[^>]{0,1100}>','',x)
    x=unicodedata.normalize('NFKC',re.sub(r'[\x00-\x08\x0b-\x1f\x7f\u200b-\u200f\ufeff]','',x))
    x=' '.join(x.split())
    if title:return x[:limit].strip()
    x=re.sub(r'^(?:abstract|摘要|summary)(?:[.：: ]+|\b)','',x,flags=re.I)
    return x[:limit].strip()
def fold(s):
    x=unicodedata.normalize('NFKD',s.casefold().replace('ı','i').replace('đ','d').replace('ø','o'))
    return re.sub('[^a-z0-9\u3400-\u9fff]+',' ',''.join(c for c in x if not unicodedata.combining(c))).strip()
def doi(v):
    if not v:return ''
    a=re.sub(r'^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)','',str(v).strip(),flags=re.I).casefold()
    if not re.fullmatch(r'10\.\d{4,9}/[^\s\x00-\x1f<>"\\]{1,205}',a):return ''
    return a
def legal_url(s):
    try:u=url.urlsplit(s)
    except ValueError:return False
    return u.scheme=='https' and bool(u.hostname) and not u.username and not u.password and not re.search(r'[\x00-\x20\\<>"]',s)
def href(p):
    if p.get('url') and legal_url(p['url']):return p['url']
    return 'https://doi.org/'+url.quote(p['id'],safe='/:().-_')
def chinese(v):
    return len(re.findall('[\u3400-\u9fff]',v))>=5 and len(re.findall('[\u3400-\u9fff]',v))*5>=len(v)
def valid_date(s):
    if not s or not isinstance(s,str):return ''
    z=re.match(r'^((?:19|20)\d\d(?:-\d\d(?:-\d\d)?)?)',s.strip())
    if not z:return ''
    d=z[1]
    try:datetime.fromisoformat(d+'-01-01'[max(0,len(d)-4):])
    except ValueError:return ''
    return d
def crdate(a,key):
    try:
        x=a[key]['date-parts'][0]
        return valid_date('-'.join(f'{int(i):02}' for i in x[:3]))
    except (KeyError,IndexError,TypeError,ValueError):return ''
# Some Crossref deposits interleave personal names and their postal affiliations.
# Retain uncertain organisations in the record and never strip an institutional byline.
INSTITUTION=re.compile(r'\b(?:universit\w*|faculty of|department of|department\b|school of|laborator(?:y|ies)|institute of|institution of|research institute|college of|college\b|academy of sciences|corporation|earthquake administration|co[., ]+ltd|inc\.|geological survey|prefectural government)\b|大学|研究所|学院',re.I)
COLLECTIVE=re.compile(r'\b(?:project|cruise|consortium|collaboration|expedition|members|network|team|group|collaborators|investigators|committee|task force)\b|项目组|专家组|工作组|研究团队|课题组',re.I)

def byline(p):
    names=p.get('authors')or[]
    if p.get('kind')not in ('preprint','article','conference') or 'Crossref'not in p.get('sources',[]) or len(names)<2:return p
    if not any(',' in s or len(s)>24 or re.search(r'\d{3}',s)for s in names):return p
    def likely_person(s):
        if not 3<=len(s)<=55 or INSTITUTION.search(s) or COLLECTIVE.search(s):return False
        return not re.search(r'\d|[,;/@]',s) and (2<=len(s.split())<=6 or bool(re.fullmatch(r'[\u3400-\u9fff]{2,5}',s)))
    def affiliation(s):
        if COLLECTIVE.search(s):return False
        if s.startswith(',') and len(s)>22:return True
        return INSTITUTION.search(s) and (','in s or re.search(r'\d{3}',s) or re.match(
           r'^(?:faculty|institute|department|school|college|laboratory) of ',s,re.I) and len(s)>28)
    if not any(likely_person(s) for s in names):return p
    extra=[s for s in names if affiliation(s)]
    if not extra:return p
    out=dict(p,authors=[s for s in names if s not in extra])
    out['organizations']=list(dict.fromkeys(p.get('organizations',[])+[s.lstrip(', ').strip()for s in extra]))
    if p.get('authorCount'):out['authorCount']=max(len(out['authors']),p['authorCount']-len(extra))
    return out

OTHER_SCRIPT=re.compile(r'[\u3040-\u30ff\uac00-\ud7af\u0400-\u052f\u0600-\u06ff\u0e00-\u0e7f]{2,}')
OTHER_TITLE=re.compile(
    r'\b(?:el|los|del|la|un|los efectos de|análisis del)\s+(?:terremoto|sismo|sismos|tsunami|séisme|terremoti)\b|'
    r'\b(?:sismo|terremoto|terremoti|séisme|sismos|tsunami)\s+(?:de|del|du|della|dell|des|em|na|en el|en la)\b|'
    r'\b(?:gempa ?bumi|akibat gempa|dampak gempa|analisis gempa|depremi(?:nin)?|depremleri|erdbeben von)\b',re.I)

def clean_magnitude(title):
    # Broken italic/subscript markup in older deposited Chinese titles.
    # Require the full scale and a following digit. Never infer a magnitude.
    return re.sub(r'Mem>([sSwWbB])sub>(?=\s*\d)',r'M\1',title)

def supported_language(kind,title,declared=''):
    """Restrict new papers, never agency products. A missing code is not proof."""
    if kind not in ('article','preprint','conference'):return True
    tag=(declared or '').lower().replace('_','-').split('-')[0] if isinstance(declared,str) else ''
    if tag not in ('','en','eng','zh','zho','chi','cmn','yue','und','mul','unknown'):return False
    if OTHER_SCRIPT.search(title):return False
    return not OTHER_TITLE.search(title)

def record(src,key,kind,title,authors,journal,date,basis,abstract='',rel=None,_issns=None,**more):
    title=clean_magnitude(text(title,850,title=True));date=valid_date(date);abstract=text(abstract,10500)
    if not key or not kind or not date or int(date[:4])<2000 or len(title)<9 or title.endswith('...'):return
    reviewed=FIELD_REPORTS.get(key) if 'J-STAGE' in more.get('sources',()) else None
    if not (reviewed and reviewed['title']==title) and not supported_language(kind,title):return
    if BAD.search(title) or re.search(r'(?:-(?:rc|ac|cc|ec|ar|ce)\d+|\.s\d+|\.supp\.\d+|/supp(?:lementary)?\w*|\.(?:s|suppl)\.\d+)$',key,re.I):return
    if '.figshare.' in key and not (kind=='data' and src=='DataCite' and more.get('depositType')=='Dataset'):return
    if any(k in key for k in ['10.64628/','10.62481/','/geol.s.','/gsa.s.','/peerj-presso','10.13140/rg.','/data.s.','/peer-review.']):return
    # Crossref and OpenAlex both carry U+FFFD in this Eos news title.
    # https://eos.org/research-spotlights/turkiye-syria-temblors-reveal-missing-piece-in-earthquake-physics
    if key=='10.1029/2025eo250144':
        title=title.replace('T\ufffdrkiye-Syria','Türkiye-Syria')
        kind='report'
    if key=='10.1080/00288306.2012.697472':
        title=title.replace('geodetic dataand observations','geodetic data and observations')
    # Copernicus assigns DOIs to both EGU meeting contributions and
    # discussion papers. A DOI by itself does not establish peer review.
    meeting=re.fullmatch(r'10\.5194/egusphere-egu((?:20)?[1-3]\d)-[0-9]+',key)
    if meeting and kind in ('article','preprint','conference'):
        kind='conference';journal='EGU General Assembly 20'+meeting[1][-2:]
    # OpenAlex can expand AJG into a similarly abbreviated medical journal.
    # The 10.14866/ajg series is the Japanese Geographers' General Meeting.
    # https://www.jstage.jst.go.jp/article/ajg/2012a/0/2012a_100018/_article/-char/en
    if re.fullmatch(r'10\.14866/ajg\.20\d{2}[as]\.0_\d+',key):
        kind='conference';journal='日本地理学会発表要旨集'
    if kind=='preprint':
        platform=next((v for k,v in PREPRINTS.items()if key.startswith(k)),'')
        if src=='Crossref' and not platform:return
        if key.startswith('10.5194/') and not re.match(r'10\.5194/(?:(?:egusphere|[a-z]+)-\d{4}-\d+|(?:nhessd|sed|npgd|essdd|osd|tcd|esurfd|hessd|esdd|acpd)-\d+-\d+-20\d\d)$',key):return
        if platform:journal=platform
    if kind=='article' and (key.startswith(('10.31223/','10.2139/','10.22541/','10.21203/','10.1002/essoar.','10.48550/arxiv.','10.5281/','10.5194/egusphere-')) or not journal):return
    auth=[text(z,105) for z in authors if z and len(str(z).strip())>1]
    p=dict(id=key,kind=kind,title=title,authors=auth[:300],journal=text(journal,170),date=date,basis=basis,sources=[src])
    if len(auth)>300:p['authorCount']=len(auth)
    if abstract and len(abstract)>=100 and fold(abstract)!=fold(title) and not re.match(r'^(?:no abstract|abstract is not|not available|this dataset has no abstract|abstract not available)',abstract,re.I):
        p['_abstract']=abstract
    links=sorted(set(k for k in (rel or []) if k and k!=key))
    if links:p['related']=links
    p.update({k:v for k,v in more.items()if v})
    return byline(normalize_serial(p,_issns))
def crossref_alerts(record):
    """A correction to a paper is not a withdrawal of that paper."""
    marker=doi(record.get('DOI'))
    if not marker:return {}
    signals={}
    title=text(record.get('title'),420)
    if re.match(r'^\s*(?:\[?(?:WITHDRAWN|RETRACTED|WITHDRAWAL)\]?\s*[:.\-–—]|撤稿\s*[:：])',title,re.I):
        signals[marker]={'source':'title'}
    for item in record.get('update-to')or[]:
        if not isinstance(item,dict):continue
        action=str(item.get('type')or'').strip().lower()
        target=doi(item.get('DOI')or item.get('doi'))
        if action in ('retraction','withdrawal') and target and target!=marker:
            signals[target]={'source':action,'notice':marker}
    return signals

# "Proceedings" can be part of a journal's registered name. Use a finite
# list of verified periodicals, never a blanket override of conference papers.
PNAS='Proceedings of the National Academy of Sciences'
SERIAL_TITLES={
    re.sub(r'[\W_]+',' ',name.casefold()).strip():target
    for target,aliases in {
        PNAS:('PNAS',PNAS+' of the United States of America','Proc Natl Acad Sci U S A','Proc Natl Acad Sci USA'),
        'Proceedings of the Japan Academy, Series B':('Proceedings of the Japan Academy, Series B, Physical and Biological Sciences',),
        "Proceedings of the Geologists' Association":(),
        'Proceedings of the Bulgarian Academy of Sciences':(),
        'Proceedings of NAS RA. Earth Sciences':(),
        'Proceedings of the IEEE':(),
        'Journal of Geography (Chigaku Zasshi)':('Chigaku Zasshi (Jounal of Geography)',),
        'Earthquake Science':('地震学报:英文版','地震学报 英文版'),
        'Japanese Geotechnical Journal':('Jiban Kogaku Janaru (Japanese Geotechnical Journal)',),
        'IEEE Geoscience and Remote Sensing Letters':('Geoscience and Remote Sensing Letters, IEEE',),
        'Journal of Japan Society of Civil Engineers, Ser. A1 (Structural Engineering & Earthquake Engineering (SE/EE))':(
            'Journal of Japan Society of Civil Engineers, Ser. A1 (Structural Engineering ^|^ Earthquake Engineering (SE/EE))',),
        'IEEE Transactions on Geoscience and Remote Sensing':('Geoscience and Remote Sensing, IEEE Transactions on',),
        'Proceedings of the Royal Society A: Mathematical, Physical and Engineering Sciences':(),
        'Proceedings of the Royal Society B: Biological Sciences':(),
    }.items()
    for name in (target,*aliases)
}
def serial_title(name):
    return SERIAL_TITLES.get(re.sub(r'[\W_]+',' ',text(name).casefold()).strip())

# Same printed name, different publishers and editorial boards. A title
# alone is not enough to choose an edition. DOI prefixes are fallbacks for
# providers that omit the serial number, not evidence of an earthquake.
HOMONYMS={
    'advances in geosciences':(
        ('Advances in Geosciences (Copernicus)',{'1680-7340','1680-7359'},'10.5194/adgeo-'),
        ('Advances in Geosciences (Hans)',{'2163-3967','2163-3975'},'10.12677/ag.')),
    'geodesy and cartography':(
        ('Geodesy and Cartography (VILNIUS TECH)',{'2029-6991','2029-7009'},'10.3846/'),
        ('Geodesy and Cartography (Russia)',{'0016-7126','2587-8492'},'10.22389/')),
}
ISPRS_ARCHIVES='The International Archives of the Photogrammetry, Remote Sensing and Spatial Information Sciences'
ISPRS_ANNALS='ISPRS Annals of the Photogrammetry, Remote Sensing and Spatial Information Sciences'
EOS_TRANSACTIONS='Eos, Transactions American Geophysical Union'
SERIES_KINDS={'Eos':'report',EOS_TRANSACTIONS:'report','Temblor':'report',ISPRS_ARCHIVES:'conference',ISPRS_ANNALS:'conference'}

def serial_identity(label,key='',issns=()):
    title=label.strip() if isinstance(label,str) else text(label)
    choices=HOMONYMS.get(title.casefold())
    if choices:
        supplied={str(c).upper() for c in ([issns] if isinstance(issns,str) else (issns or []))}
        via_number={name for name,ids,_ in choices if supplied & ids}
        via_doi={name for name,_,prefix in choices if key.startswith(prefix)}
        possible=via_number if supplied else via_doi
        if len(possible)==1 and (not via_doi or possible==via_doi):return next(iter(possible))
        return title
    if key.startswith(('10.5194/isprs-annals-','10.5194/isprsannals-')):return ISPRS_ANNALS
    if title.casefold() in ('lithosphere','litosfera','lithosphere (russia)'):
        if key.startswith('10.24930/') or title.casefold() in ('litosfera','lithosphere (russia)'):
            return 'Lithosphere (Russia)'
    if title.casefold()=='journal of remote sensing' and (key.startswith('10.11834/') or '1007-4619' in (issns or [])):
        return 'National Remote Sensing Bulletin'
    if title.casefold()=='journal of the japan society of photogrammetry and remote sensing':
        return 'Journal of the Japan Society of Photogrammetry and Remote Sensing'
    if key.startswith(('10.5194/isprs-archives-','10.5194/isprsarchives-')):return ISPRS_ARCHIVES
    if re.fullmatch(r'eos,? transactions american geophysical union',title,re.I):return EOS_TRANSACTIONS
    if title.casefold()=='eos':return 'Eos'
    if title.casefold()=='temblor':return 'Temblor'
    if title.casefold() in ('fizika zemli','физика земли'):return 'Физика Земли'
    if title.casefold()=='doklady rossijskoj akademii nauk. nauki o zemle':
        return 'Доклады Российской академии наук. Науки о Земле'
    if title.casefold()=='science in china series e: technological sciences':
        return 'Science China Technological Sciences'
    # A bilingual source label can contain the English translation of a
    # different edition. Keep the Russian-language DOI with its own journal.
    if key.startswith(('10.31857/s00023337','10.7868/s00023337')) and title.lower().startswith('физика земли'):
        return 'Физика Земли'
    if key.startswith(('10.31857/s26867397','10.7868/s30345065','10.83906/s30345065')) and title.lower().startswith('доклады российской академии наук'):
        return 'Доклады Российской академии наук. Науки о Земле'
    if key.startswith('10.6038/pg') and title.casefold()=='progress in geophysics':
        return '地球物理学进展'
    return title

def normalize_serial(p,issns=None):
    if p.get('kind') not in ('article','report','conference'):return p
    name=serial_identity(p.get('journal'),p.get('id',''),issns)
    if name:p['journal']=name
    if p['kind']=='article' and name in SERIES_KINDS:p['kind']=SERIES_KINDS[name]
    return p

# J-STAGE evidence from the issue abstract or inspected figures. Keep the
# year precision when the publisher supplies no month or day. Do not attach
# a previous observation to a correction, competing journal or changed title.
FIELD_REPORTS=read(CONFIG/'field-reports.json',{})

def crossref(a):
    kind={'journal-article':'article','posted-content':'preprint','proceedings-article':'conference','report':'report'}.get(a.get('type'))
    if not kind or a.get('update-to'):return
    key=doi(a.get('DOI'))
    journal=a.get('container-title')or(a.get('publisher') if kind!='article' else '')
    if kind=='article' and (periodical:=serial_title(journal)):journal=periodical
    elif kind=='article' and re.search(r'\b(abstracts|conference series|procedia|meeting|proceedings|transactions of the .*conference|web of conferences)\b',text(journal),re.I):kind='conference'
    if kind=='article' and re.search(r'\b(preprints|discussions|arxiv)\b',text(journal),re.I):kind='preprint'
    links=[]
    for type_,rel in (a.get('relation')or{}).items():
        if type_ in ('is-preprint-of','has-preprint','is-version-of','has-version','is-identical-to'):
            links.extend(doi(v.get('id'))for v in rel if v.get('id-type')=='doi')
    for dt,name in [('posted','posted'),('published-online','online'),('published','published'),('created','registered')]:
        if date:=crdate(a,dt):break
    registered=crdate(a,'created')
    if date>now().date().isoformat() and registered and name=='published':date=registered;name='registered'
    auth=[(p.get('name') or (p.get('given','')+' '+p.get('family',''))).strip()for p in (a.get('author')or[])]
    report=FIELD_REPORTS.get(key)
    if (kind=='article' and report and text(a.get('title'),title=True) in ('',report['title'])
            and serial_identity(journal,key,a.get('ISSN'))==report['journal']
            and date and (report['published'].startswith(date) or date==report['published'])):
        return record('Crossref',key,kind,report['title'],auth or report.get('authors',[]),journal,
                      report['published'],'published',a.get('abstract'),links,
                      registered=registered,sources=['Crossref','J-STAGE'],_issns=a.get('ISSN'))
    if not supported_language(kind,'',a.get('language')):return
    return record('Crossref',key,kind,a.get('title'),auth,journal,date,name,a.get('abstract'),links,registered=registered,_issns=a.get('ISSN'))
# OpenAlex source IDs checked against ISSNs. Catch Mandarin titles absent from English keyword searches.
CN_JOURNALS={
    'S2764368349':'地球物理学报', 'S135168741':'地震学报', 'S2764844618':'地震地质',
    'S4306508524':'地震', 'S4306546019':'国际地震动态', 'S4306546646':'大地测量与地球动力学',
    'S2764725926':'武汉大学学报（信息科学版）', 'S4210233099':'地球科学',
    'S2764997981':'华北地震科学','S4306544030':'内陆地震','S7407061556':'地震科学进展',
    'S7407151850':'中国地震','S2764975289':'地质力学学报','S4210174951':'中国科学：地球科学',
    'S4210173430':'科学通报','S7407061810':'地球与行星物理论评'}
OA_REGIONAL={**CN_JOURNALS,'S7407062039':'Science of Tsunami Hazards'}
def oa_alerts(r):
    """Only a valid DOI and an explicit Boolean flag are actionable."""
    key=doi(r.get('doi'))
    return {key:{'source':'OpenAlex'}} if key and r.get('is_retracted') is True else {}

# The GeoscienceWorld catalogue has stable volume, issue, page and record
# links even for some SSA items without a resolvable Crossref registration.
SSA={
    'S183957208':('srl','Seismological Research Letters'),
    'S59098468':('bssa','Bulletin of the Seismological Society of America'),
}
def ssa_link(name,link,title):
    journal=next((code for code,label in SSA.values() if name==label),None)
    if not journal:return False
    article=re.fullmatch(r'https://pubs\.geoscienceworld\.org/ssa/'+journal+
             r'/article(?:-abstract)?/[1-9]\d{0,2}/[1-9]\d?[A-Za-z]?/[1-9]\d{0,4}/[1-9]\d{3,8}/([A-Za-z0-9-]{14,160})',link or '')
    if not article:return False
    slug=fold(article[1]).replace(' ','')
    return bool(len(slug)>=14 and fold(title or '').replace(' ','').startswith(slug))

def ssa_identity(p):
    return bool('OpenAlex' in p.get('sources',()) and p.get('authors') and
                re.fullmatch(r'oa-w[0-9]{5,14}',p.get('id','')) and
                ssa_link(p.get('journal'),p.get('url'),p.get('title')))

# Retired index-only handles point at the checked journal record. A later
# record with an actual DOI still follows the normal DOI path.
RETIRED_OPENALEX={k for k in read(CONFIG/'work-redirects.json',{})if k.startswith('oa-w')}
def openalex(a):
    if a.get('is_retracted'):return
    kind={'article':'article','preprint':'preprint','conference-paper':'conference','report':'report','dataset':'data'}.get(a.get('type'))
    if not kind or not supported_language(kind,'',a.get('language')):return
    key=doi(a.get('doi'));loc=a.get('primary_location')or{};src=loc.get('source')or{}
    source=(src.get('id')or'').split('/')[-1]
    link={}
    if not key:
        oa=a.get('id') or ''
        if kind!='article' or not re.fullmatch(r'https://openalex\.org/W[0-9]{5,14}',oa):return
        key='oa-'+oa.split('/')[-1].lower()
        if key in RETIRED_OPENALEX:return
        if source in OA_REGIONAL:link={'url':oa}
        elif source in SSA and SSA[source][1]==src.get('display_name') and a.get('authorships') and ssa_link(
                src['display_name'],loc.get('landing_page_url'),a.get('title')):
            link={'url':loc['landing_page_url']}
        else:return
    name=src.get('display_name')
    if source in OA_REGIONAL and source not in CN_JOURNALS:name=OA_REGIONAL[source]
    if source in CN_JOURNALS:
        local=CN_JOURNALS[source]
        name=local+(' · '+name if name and not re.search('[\u3400-\u9fff]',name) else '')
    if kind=='article' and src.get('type')in('repository','book series'):return
    if kind=='article' and src.get('type')=='conference':kind='conference'
    elif kind=='article' and (periodical:=serial_title(name)):name=periodical
    elif kind=='article' and re.search('proceedings|conference series|web of conferences',name or '',re.I):kind='conference'
    ab=a.get('abstract_inverted_index')or{}
    absstr=' '.join(w for _,w in sorted((i,w) for w,idx in ab.items() for i in idx if 0<=i<2000))
    au=[(v.get('author')or{}).get('display_name')or v.get('raw_author_name') for v in a.get('authorships',[])]
    # A few publisher affiliations leak into the name, even for a solo author.
    au=[re.sub(r'\s*(?:\*?correspondence\s*:|email correspondence\b|e-?mail\s*:).*$', '',s or '',flags=re.I).strip() for s in au]
    au=[s.partition(' ')[0] if re.fullmatch(r'([\u3400-\u9fff]{2,5}) \1',s) else s for s in au]
    dt=a.get('publication_date') or ''
    if dt.endswith('-01-01'):dt=dt[:4]
    title=a.get('title')
    # Correct only these three verified publication identities. The index
    # attaches a running header to one title and conflates two Tao authors.
    if source in SSA and not doi(key):
        if not any(au):return
        if key=='oa-w3139036981' and '/593424/' in link['url']:au=['Zelin Cao','Xiaxin Tao','Zhengru Tao']
        if key=='oa-w2975734601' and '/572980/' in link['url']:
            title=title.removesuffix('Probabilistic Seismic Hazard Analysis of Victoria, British Columbia')
            au=['Jacob Kukovica','Hadi Ghofrani','Sheri Molnar','Karen Assatourians']
        if key=='oa-w3159279168' and '/595801/' in link['url']:
            title=title.replace('Network-An Experiment','Network – An Experiment')
            au=['Sarah Mader','Joachim R. R. Ritter']
    return record('OpenAlex',key,kind,title,au,name or ('Repository' if kind=='data' else ''),dt,'indexed',absstr,_issns=src.get('issn'),**link)
def datacite(x):
    from deposits import additional,unsuitable,unverified_claim
    a=x.get('attributes') or x
    typ=(a.get('types') or {}).get('resourceTypeGeneral')
    kind={'Preprint':'preprint','Dataset':'data','Report':'report','ConferencePaper':'conference'}.get(typ)
    key=doi(a.get('doi'))
    if not key or a.get('state','findable')!='findable' or x.get('id') and doi(x['id'])!=key:return
    title=(a.get('titles') or [{}])[0].get('title')
    # A dataset suitability check must not discard a scientific preprint
    # about prediction performance. Scholarly records still pass scope checks.
    if unverified_claim(key,title) or (kind!='preprint' and unsuitable(key,title)):return
    publisher=a.get('publisher') or ''
    if isinstance(publisher,dict):publisher=publisher.get('name','')
    def clean(s):
        return re.sub(r'(?i)\b[\w.+%-]+@[\w.-]+\.[a-z]{2,}\b','',text(s)).strip()
    def creator(v):
        # Some DesignSafe deposits carry only structured names.
        return clean(v.get('name')) or ' '.join(filter(None,(clean(v.get('givenName')),clean(v.get('familyName')))))
    au=[n for v in a.get('creators') or [] if (n:=creator(v))]
    desc=a.get('descriptions') or []
    ab=next((clean(v.get('description')) for v in desc if v.get('descriptionType')=='Abstract'),'')
    if not kind or '.figshare.' in key:
        if kind and kind!='data':return
        manifest=' '.join(clean(v.get('description')) for v in desc if v.get('descriptionType') in ('Abstract','Methods','TechnicalInfo','Other'))
        if not additional(key,publisher,typ,title,au,manifest):return
        kind='data'
    links=[doi(r.get('relatedIdentifier'))for r in a.get('relatedIdentifiers') or [] if r.get('relationType')in('IsVersionOf','HasVersion','IsIdenticalTo','IsPreprintOf','HasPreprint','IsNewVersionOf','IsPreviousVersionOf') and r.get('relatedIdentifierType')=='DOI']
    # DesignSafe v2 explicitly supersedes the v1 DOI in its own description.
    # Ordinary citations or a merely similar title cannot join the two.
    if kind=='data' and key.startswith('10.17603/ds2-') and re.search(r'\(Version \d+\)$',title or '',re.I):
        prior=re.search(r'\bsupersedes Version \d+\s*\(doi:\s*(10\.17603/ds2-[a-z0-9]{4}-[a-z0-9]{4})\)',ab,re.I)
        if prior and doi(prior[1])!=key:links.append(doi(prior[1]))
    dt=next((v['date']for v in a.get('dates') or [] if v.get('dateType')=='Issued' and valid_date(v.get('date'))),None)
    pub=str(a.get('publicationYear',''))
    created=valid_date(a.get('created'))
    basis='issued' if dt else ('registered' if created and created[:4]==pub else 'published')
    dt=dt or (created if basis=='registered' else pub)
    return record('DataCite',key,kind,title,au,publisher,dt,basis,ab,links,
                  registered=created,depositType=typ if kind=='data' else None)
def arxiv(body):
    # Normalize both the search API and official subject announcements.
    root=xml.fromstring(body)
    if root.tag.split('}')[-1]!='feed':raise ValueError('arXiv feed expected')
    for x in root.findall('{*}entry'):
        raw=(x.findtext('{*}id')or'').strip()
        announce=(x.findtext('{*}announce_type')or'').strip().casefold()
        from_atom=raw.lower().startswith('oai:arxiv.org:')
        id0=raw.split(':')[-1] if from_atom else raw.split('/abs/')[-1]
        if not re.fullmatch(r'\d{4}\.\d{4,5}(?:v[1-9]\d{0,3})?',id0):
            if re.fullmatch(r'[a-zA-Z.-]+/\d{7}(?:v\d+)?',id0):continue # pre-2010 legacy ID
            raise ValueError('arXiv entry id')
        version=re.search(r'v(\d+)$',id0)
        key=doi('10.48550/arXiv.'+re.sub(r'v\d+$','',id0))
        authors=[v.findtext('{*}name') for v in x.findall('{*}author')]
        if not authors:authors=[v.strip() for n in x.findall('{*}creator') for v in (n.text or '').split(',') if v.strip()]
        abstract=x.findtext('{*}summary')or''
        published=x.findtext('{*}published')
        change=valid_date(x.findtext('{*}updated'))
        basis='posted'
        if from_atom:
            # The Atom feed's 'published' is the announcement, not first posting
            # for replacements. 'updated' is the feed build time.
            abstract=re.sub(r'^\s*arXiv:\S+\s+Announce Type:\s*\S+\s*(?:Abstract:\s*)?','',abstract,flags=re.I)
            change=valid_date(published)
            if announce not in ('new','cross') or (version and int(version[1])>1):basis='seen'
        yield record('arXiv',key,'preprint',x.findtext('{*}title'),authors,'arXiv',published,basis,abstract,
                     [doi(x.findtext('{*}doi') or x.findtext('{*}DOI'))],updated=change,
                     url='https://arxiv.org/abs/'+id0,revision=int(version[1]) if version else None)
def merge(a,b):
    if not a:return b
    if not b:return a
    def weight(r):
        return max([{'编辑核对':10,'期刊官网':9,'arXiv':8,'EarthArXiv':8,'Copernicus':8,'Crossref':6,'DataCite':5,'OpenAlex':2}.get(k,3)for k in r['sources']])
    if (a.get('revision',0),weight(a))<(b.get('revision',0),weight(b)):a,b=b,a
    revision=a.get('revision',0)>b.get('revision',0)
    r={**b,**a}
    if revision and a.get('revision',0)>1:
        # Never carry over a superseded abstract or machine interpretation.
        for k in ('_abstract','translation','zh','en','model','abstractAvailable','textKey','terms','scopeSignals'):
            if k not in a:r.pop(k,None)
    # A changed title may describe a different earthquake or research outcome.
    # Do not lend it the older title's abstract, instrument tags or geolocation.
    changed=fold(a['title'])!=fold(b['title'])
    if changed:
        for k in ('_abstract','scopeSignals','abstractAvailable','textKey','terms','depositType','translation',
                  'zh','en','model','publisherTitle','tags','events','proof','inferred'):
            if k not in a:r.pop(k,None)
    elif a['title']!=b['title'] and 'scopeSignals' not in a:r.pop('scopeSignals',None)
    for key in ['_abstract','authors']:
        if changed and key=='_abstract':continue
        if revision and ((key=='_abstract' and a.get('revision',0)>1)or a.get(key)):continue
        if len(b.get(key)or'')>len(a.get(key)or''):r[key]=b[key]
    for key in ('sources','related'):
        u=sorted(set(a.get(key,[])+b.get(key,[])))
        if u:r[key]=u
    # Refresh metadata for the same DOI without changing its original discovery date.
    if a.get('added') or b.get('added'):
        r['added']=min(v for v in (a.get('added'),b.get('added')) if v)
    if a.get('indexedAt') or b.get('indexedAt'):
        r['indexedAt']=min(v for v in (a.get('indexedAt'),b.get('indexedAt')) if v)
    if a.get('basis')==b.get('basis') and a.get('basis') in ('seen','posted') and a.get('date') and b.get('date') and len(a['date'])==len(b['date']):
        r['date']=min(a['date'],b['date'])
    if b.get('date') and b.get('basis')!='seen' and (a.get('basis')=='seen' or
           (len(b['date'])>len(a.get('date','')) and b['date'].startswith(a.get('date','')))):
        r.update(date=b['date'],basis=b['basis'])
    # An issue index can expose just next year's volume. A verified
    # first-online date on the same publisher article survives those
    # shallower refreshes, without crossing title or edition changes.
    if (not changed and not revision and a.get('id')==b.get('id')
            and a.get('kind')==b.get('kind')=='article'
            and a.get('basis')=='published' and len(a.get('date','')) in (4,7)
            and b.get('basis')=='online' and '期刊官网' in b['sources']
            and len(valid_date(b.get('date')))==10 and b['date']<a['date']):
        r.update(date=b['date'],basis='online')
    if b.get('publisherTitle') and not a.get('publisherTitle') and b['title']==a['title']:
        r['translation']=b['translation']
    if r.get('title')!=b.get('title') and b.get('model') and not a.get('model'):
        for field in ('translation','zh','en','model','publisherTitle'):r.pop(field,None)
    return normalize_serial(r)
def copernicus_edition(key):
    """Copernicus also registered some 2016 ISPRS pages without a hyphen."""
    if re.fullmatch(r'10\.5194/isprs(?:annals|archives)-[a-z0-9-]+-2016',key):
        return key.replace('/isprs','/isprs-',1)
    return ''

def family(k):
    if k.startswith(('10.21203/','10.22541/')):return re.sub(r'/v\d+$','',k)
    if k.startswith(('10.1002/essoar.',)):return re.sub(r'\.\d+$','',k)
    if k.startswith(('10.20944/',)):return re.sub(r'\.v\d+$','',k)
    return k
class Families:
    """Union only identified versions or unambiguous identical title / author."""
    def __init__(self,works):
        self.parents={};self.works=works;self.titles={};self.keys={}
        editions={};publisher_copies={}
        for k,p in works.items():
            self.union(k,family(k))
            if (alias:=copernicus_edition(k)) and (canonical:=works.get(alias)):
                if (p['kind']==canonical['kind']=='conference' and p['title']==canonical['title']
                        and p.get('date') and p['date']==canonical.get('date')
                        and p.get('authors') and p['authors']==canonical.get('authors')):
                    self.union(k,alias)
            inferred=p.get('inferred')
            if inferred in works and p['kind']=='preprint' and works[inferred]['kind']in ('article','preprint'):
                self.union(k,inferred)
            for d in p.get('related',[]):
                if d in works and (works[d]['kind']=='data')!=(p['kind']=='data'):continue
                self.union(k,d)
            if p['kind'] not in ('article','preprint','data'):continue
            title=''.join(fold(p['title']).split())
            # An old publisher landing page can later carry a DOI. Use the
            # exact URL, title and venue. Never merge competing DOIs.
            if p['kind']=='article' and p.get('url','').startswith(('https://dzyj.paperopen.com/#/digest?ArticleID=','https://html.rhhz.net/CHXB/html/')):
                publisher_copies.setdefault((p['url'],p['journal'],title),[]).append(k)
            # For a long literal title, title + journal + year identify
            # OpenAlex duplicates even when it romanizes Chinese bylines.
            # Never merge two different publisher IDs on that rule.
            if p['kind']=='article' and (len(title)>=48 or len(re.findall('[\u3400-\u9fff]',title))>=18):
                venue=fold((p.get('journal') or '').partition(' · ')[0])
                if venue and p.get('date'):
                    editions.setdefault((title,venue,p['date'][:4]),[]).append(k)
            # Only a literal bilingual title from the journal may bridge the
            # publisher's Chinese record and an English-only OpenAlex copy.
            # Generated translations must never become identity evidence.
            if (p['kind']=='article' and p.get('publisherTitle') and
                '期刊官网' in p.get('sources',()) and chinese(p['title']) and p.get('date')):
                parallel=''.join(fold(p.get('translation') or '').split())
                venue=fold((p.get('journal') or '').partition(' · ')[0])
                if venue and len(parallel)>=48 and not chinese(parallel):
                    editions.setdefault((parallel,venue,p['date'][:4]),[]).append(k)
            if not p['authors']:continue
            # Chinese titles are often short. Only fold an OA-only copy into
            # its DOI edition if the authors, year, journal and title all agree.
            short=len(title)<26
            if short and (p['kind']!='article' or len(re.findall('[\u3400-\u9fff]',title))<12):continue
            auth=fold(p['authors'][0]).split()
            if not auth:continue
            group='data' if p['kind']=='data'else'paper'
            sign=(title,group,(p.get('journal') or '').partition(' · ')[0] if short else '')
            for prior,other in self.titles.get(sign,[]):
                same=sorted(auth)==sorted(other) or (len(title)>52 and
                    any(len(t)>2 for t in set(auth)&set(other)) and
                    sorted(v[0] for v in auth)==sorted(v[0] for v in other))
                if same and (p['kind']!=works[prior]['kind'] or p['kind']!='article' or
                             (k.startswith('oa-')!=prior.startswith('oa-') and p['date'][:4]==works[prior]['date'][:4])):self.union(prior,k)
            self.titles.setdefault(sign,[]).append((k,auth))
        for matches in editions.values():
            if len(matches)<2:continue
            primary=[key for key in matches if not key.startswith('oa-')]
            if len(primary)==1:
                for alias in matches:self.union(primary[0],alias)
        for copies in publisher_copies.values():
            primary=[k for k in copies if doi(k)]
            if len(primary)==1:
                for alias in copies:
                    if alias.startswith(('dzyj-','chxb-')):self.union(primary[0],alias)
    def find(self,k):
        p=self.parents.setdefault(k,k)
        if p!=k:self.parents[k]=self.find(p)
        return self.parents[k]
    def union(self,a,b):
        x=self.find(a);y=self.find(b)
        if x!=y:self.parents[y]=x
    def groups(self):
        groups={}
        for k,p in self.works.items():groups.setdefault(self.find(k),[]).append(p)
        for vv in groups.values():
            vv.sort(key=lambda p:({'article':5,'preprint':4,'conference':3,'data':2,'report':1}[p['kind']],not copernicus_edition(p['id']),not p['id'].startswith('oa-'),not p['id'].startswith(('dzyj-','chxb-','dzcn-','ddcn-','zgdz-')),p.get('updated',p['date']),p.get('registered',''),p['id']),reverse=True)
            yield vv
