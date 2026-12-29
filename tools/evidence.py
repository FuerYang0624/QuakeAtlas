"""Lightweight evidence checks for generated text. Source languages use the same physical units."""
from __future__ import annotations
import calendar
import re
import unicodedata
from datetime import date

MONTHS={name.lower():i for i in range(1,13)for name in (calendar.month_abbr[i],calendar.month_name[i])}
MONTHS['sept']=9
MONTH_WORDS='|'.join(sorted(MONTHS,key=len,reverse=True))
ENGLISH_DATE=(
    re.compile(rf'(?<![\d.])(?P<d>\d{{1,2}})(?:st|nd|rd|th)?\s+(?P<m>{MONTH_WORDS})\.?,?\s+(?P<y>(?:19|20)\d{{2}})(?!\d)',re.I),
    re.compile(rf'\b(?P<m>{MONTH_WORDS})\.?\s+(?P<d>\d{{1,2}})(?:st|nd|rd|th)?(?:\s*,\s*|\s+)(?P<y>(?:19|20)\d{{2}})(?!\d)',re.I))
ISO_DATE=re.compile(r'(?<!\d)((?:19|20)\d{2})\s*[-./]\s*(\d{1,2})\s*[-./]\s*(\d{1,2})(?!\d|\.\d)')
CN_DATE=re.compile(r'(?<!\d)((?:19|20)\d{2})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日')
DAY_FIRST=re.compile(r'(?<![\d.])(\d{1,2})\s*日\s*(\d{1,2})\s*月\s*((?:19|20)\d{2})\s*年')
# A year or month can be shared across multiple events in the same citation.
PAIR_LEFT=re.compile(rf'(?<![\d.])(\d{{1,2}})(?:st|nd|rd|th)?(?:\s+({MONTH_WORDS})\.?)?\s*(?:-|,?\s*and|&|to|through|,)\s*$',re.I)
US_PAIR=re.compile(rf'\b({MONTH_WORDS})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?\s*(?:-|,?\s*and|&|to|through|,)\s*(?:({MONTH_WORDS})\.?\s+)?(\d{{1,2}})\s*,?\s*((?:19|20)\d{{2}})\b',re.I)
CN_PAIR=re.compile(r'((?:19|20)\d{2})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日?\s*(?:-|至|到|和|与|、|及|及其)\s*(?:(\d{1,2})\s*月)?\s*(\d{1,2})\s*日')
YEAR_FIRST=re.compile(rf'\b((?:19|20)\d{{2}})[ ,]+({MONTH_WORDS})\.?\s+(\d{{1,2}})(?!\d|\.\d)',re.I)
NUMERIC_END=re.compile(r'(?<![\d.])(\d{1,2})[/-](\d{1,2})[/-]((?:19|20)\d{2})\b')
NAMED_DAY=re.compile(rf'(?<![\d.])(\d{{1,2}})\s+({MONTH_WORDS})\b|\b({MONTH_WORDS})\s+(\d{{1,2}})(?!\d|\.\d)',re.I)
def clean(s):
    return re.sub('[‐‑‒–—−]','-',unicodedata.normalize('NFKC',s or ''))
def date_text(s):
    s=clean(s)
    s=re.sub(rf'\b({MONTH_WORDS})[ ,/-]+(\d{{1,2}})[/-]((?:19|20)\d{{2}})\b',r'\1 \2 \3',s,flags=re.I)
    s=re.sub(rf'\b({MONTH_WORDS}),\s*(\d{{1,2}})\b',r'\1 \2',s,flags=re.I)
    s=re.sub(rf'(?<=\d),\s*({MONTH_WORDS})',r' \1',s,flags=re.I)
    s=re.sub(r'((?:19|20)\d{2}年)[）)]\s*(?=\d{1,2}月)',r'\1',s)
    return s

def dates(s):
    s=date_text(s)
    s=re.sub(r'(?<=\d)\s*(?:st|nd|rd|th)\b(?:\s+of\b)?','',s,flags=re.I)
    s=re.sub(rf'\b({MONTH_WORDS})\.(?=\d)',r'\1 ',s,flags=re.I)
    s=re.sub(rf'(\d)/({MONTH_WORDS})/(\d)',r'\1 \2 \3',s,flags=re.I)
    out={(int(y),int(m),int(d))for pattern in (CN_DATE,ISO_DATE)for y,m,d in pattern.findall(s)}
    out.update((int(y),int(m),int(d)) for d,m,y in DAY_FIRST.findall(s))
    for pattern in ENGLISH_DATE:
        for m in pattern.finditer(s):
            year,month=int(m['y']),MONTHS[m['m'].lower()]
            out.add((year,month,int(m['d'])))
            if pattern is ENGLISH_DATE[0] and (start:=PAIR_LEFT.search(s[max(0,m.start()-35):m.start()])):
                out.add((year,MONTHS[start[2].lower()]if start[2]else month,int(start[1])))
    for m,d,n,e,y in US_PAIR.findall(s):
        out.update(((int(y),MONTHS[m.lower()],int(d)),(int(y),MONTHS[(n or m).lower()],int(e))))
    for y,m,d,n,e in CN_PAIR.findall(s):
        out.update(((int(y),int(m),int(d)),(int(y),int(n or m),int(e))))
    for start in YEAR_FIRST.finditer(s):
        y,m,d=start.groups()
        out.add((int(y),MONTHS[m.lower()],int(d)))
        if second:=re.match(r'\s*(?:-|and|to)\s*(\d{1,2})(?!\d|\.\d)',s[start.end():]):
            out.add((int(y),MONTHS[m.lower()],int(second[1])))
    for a,b,y in NUMERIC_END.findall(s):
        # Day-first by default for publication dates. An isolated ambiguous
        # numeric date will be checked against the source in either order.
        out.add((int(y),int(b),int(a)) if int(b)<=12 else (int(y),int(a),int(b)))
    return out

def date_conflict(prose,source):
    """Do not convert a partial date into an exact one. Compare year/month/day as a unit."""
    claimed=dates(prose)
    if not claimed:return False
    shown=dates(source)
    for value in claimed:
        try:date(*value)
        except ValueError:return True
        if value in shown:continue
        y,m,d=value
        # A shared year can be before the date or separated by a magnitude.
        if str(y) in source:
            named={(MONTHS[(b or c).lower()],int(a or j)) for a,b,c,j in NAMED_DAY.findall(date_text(source))}
            if (m,d) in named:continue
            if re.search(rf'{m}\s*月\s*{d}(?!\d|\.\d)',source):continue
            if (m,d)==(1,1) and re.search(r"New Year.s Day",source,re.I):continue
            if any(int(a)==m and int(b)==d and int(i)==y for a,b,i in NUMERIC_END.findall(source)):continue
        return True
    return False

METHODS=(
 ('tsunami',r'海啸|海嘯|津波|\btsunami(?:s|genic\w*)?\b',r'tsunami|tsunámi|tsunamig|海啸|海嘯|津波|maremoto|цунами'),
 ('insar',r'(?<![a-z])(?:[dp]?insar|insar时序)(?![a-z])',r'insar|radar interferom|interferogram|interferometric|differential interferometry.{0,65}(?:sar|radar)|interferometr\w+ (?:sar|radar)|synthetic aperture radar interferom|干涉测量|干涉雷达|合成孔径雷达干涉'),
 ('gnss',r'(?<![a-z])(?:[ch]?gps|gnss)(?![a-z])',r'gnss|gps|global navigation satellite|satellite positioning|global positioning|全球定位|卫星定位|全球导航卫星|北斗'),
 ('NISAR',r'(?<![a-z])nisar(?![a-z])',r'nisar|nasa.isro'),
 ('DART',r'(?<![a-z])dart(?![a-z])',r'dart|deep.ocean assessment'),
 ('swot',r'(?<![a-z])swot(?![a-z])',r'swot|surface water and ocean topography'),
 ('sentinel',r'(?<![a-z])sentinel[ -]*1|哨兵一号|哨兵[ -]?1',r'sentinel[ -]*1|\bs1[ab]?\b|哨兵'),
 ('alos',r'(?<![a-z])ALOS(?:[ -]?2)?(?![a-z])|PALSAR',r'(?<![a-z])alos|palsar|advanced land observ(?:ation|ing) satellite|大地号|陆地观测卫星'),
 ('bp',r'反投影|背投影|back[ -]?projection',r'back[ -]?(?:project|propagat)|反投影|背投影|逆投影'),
 ('super',r'超剪切|supershear',r'super[- ]?shear|超剪|超切'),
 ('relocation',r'\bHypoDD\b|双差定位',r'hypodd|double[ -]?differen(?:ce|t)|双差|relative relocat|differential times'),
 ('mps',r'多点源|multi(?:ple)?[- ]point[- ]source',r'(?:multiple|multi|several|two|three|four|five|six)[- ](?:points?[- ]|source |sub)?(?:sources?|events?)|point sources|多点源|多震源'),
 ('finite',r'有限断层|finite[- ]fault',r'finite[- ]?(?:fault|source|rupture)|fault model|kinematic (?:source|rupture|inversion)|slip (?:inversion|distribution)|rupture inversion|slip model|fault plane|fault slip|有限断层|破裂过程|滑动分布|滑动反演'),
 ('mt',r'(?:矩张量|moment tensor)',r'moment[- ]?(?:seismic[- ])?tensor|矩张量|[wg]cmt|\bcmt\b'),
 ('ocean_pressure',r'海底压[力强]|ocean[- ]bottom pressure',r'seafloor pressure|pressure (?:sensor|recorder|record|gauge)|pressure data|ocean bottom pressure|dart|s net|海底压力|水压计|水壓計'),
 ('lidar',r'(?<![a-z])LiDAR(?![a-z])|激光雷达',r'lidar|laser scan|light detection and ranging|laser radar|激光雷达|激光扫描|レーザ(?:ー)?測深'),
 ('etas',r'(?<![a-z])ETAS(?![a-z])',r'etas|epidemic[- ]type|传染型余震|传染病型余震'),
 ('gnss_a',r'\bGNSS[- ]A\b|\bGPS[- ]A\b',r'(gnss|gps)[ -]?(a\b|acoustic)|acoustic ranging|海底大地测量|声学定位')
)
RULES=tuple((name,re.compile(detector,re.I),re.compile(origin,re.I))for name,detector,origin in METHODS)
def missing_methods(s,source):
    s,source=clean(s),clean(source)
    return [name for name,d,o in RULES if d.search(s) and not o.search(source)]

# Compare complete measurements instead of testing digits alone. A value in
# km/s cannot justify the same number in metres. Use explicit, unambiguous
# units only. Do not infer precision, convert units or decide which model is true.
_MEASURE=re.compile(
    r'(?<![\d.])(?P<v>\d+(?:\.\d+)?)\s*[- ]?\s*'
    r'(?P<u>millimet(?:re|er)s?|centimet(?:re|er)s?|kilomet(?:re|er)s?|met(?:re|er)s?|mm|cm|km|m|千米|公里|厘米|毫米|公分|米)'
    r'(?P<r>\s*(?:(?:/|per|每)\s*(?:s(?:ec(?:ond)?s?)?|秒)|s\s*\^?\s*-\s*1))?(?![a-z0-9²³]|[ /]*\^?[23]\b|[ ]*/)',re.I)
def measures(s):
    s=re.sub(r'(?<=\d),(?=\d{3}(?:[^\d]|$))','',clean(s))
    s=re.sub(r'(?<=\d)\s*(?:km|m)\s*(?:\^?2|\^?3)\b',' ',s,flags=re.I)
    s=re.sub(r'(?<=[m米])\s*s[$^{(\\\s]*-\s*1[\s$})]*',r'/s ',s)
    by_number={}
    for m in _MEASURE.finditer(s):
        unit=m['u'].lower()
        if unit in ('千米','公里','km') or unit.startswith('kilo'):label='km'
        elif unit in ('厘米','公分','cm') or unit.startswith('centi'):label='cm'
        elif unit in ('毫米','mm') or unit.startswith('milli'):label='mm'
        else:label='m'
        if m['r']:label+='/s'
        by_number.setdefault(float(m['v']),set()).add(label)
    return by_number

SENSES=tuple((re.compile(a,re.I),re.compile(b,re.I)) for a,b in [
    (r'\b(?:dextral|right[ -]lateral)\b|右旋|右横ずれ',r'\b(?:sinistral|left[ -]lateral)\b|左旋|左横ずれ'),
    (r'\bnormal[ -](?:fault(?:s|ing)?|slip|mechanisms?)\b|正断(?:层|型)|正斷層',r'\b(?:reverse[ -](?:fault(?:s|ing)?|slip|mechanism)|(?:over|back)?thrust(?:s|ing)?|thrust[ -]fault(?:s|ing)?)\b|逆断层|逆冲(?:断层)?|逆斷層'),
    (r'\b(?:uplift|uplifting|uplifted|uplifts|upward displacement)\b|隆升|抬升',r'\bsubsid(?:ence|ed?|ing|ent)\b|沉降|沉陷|下沉'),
    (r'\b(?:unilateral|unidirectional) rupture\b|单侧破裂|单向破裂',r'\b(?:bilateral|bidirectional) rupture\b|双侧破裂|双向破裂')
])

def contradiction(prose,source):
    if not prose:return ''
    if date_conflict(prose,source):return 'calendar'
    if why:=missing_methods(prose,source):return why[0]
    if any(c.isdigit()for c in prose) and (claimed:=measures(prose)):
        given=measures(source)
        for v,units in claimed.items():
            if v in given and not units<=given[v]:return 'units'
    a,b=clean(prose),clean(source)
    for left,right in SENSES:
        if left.search(a) and right.search(b) and not left.search(b):return 'sense'
        if right.search(a) and left.search(b) and not right.search(b):return 'sense'
    return ''
