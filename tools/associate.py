"""Conservative assignment of scientific works to independently registered earthquakes."""
from __future__ import annotations
from metadata import *
import leads
from scope_filter import positive_methods,topic_abstract
from catalogue import cases, REGIONS
from collections import defaultdict
from functools import lru_cache
from pypinyin import lazy_pinyin

TOPICS=read(CONFIG/'topics.json')
RULES={k:re.compile(regex,re.I) for k,zh,en,regex in TOPICS}
TERMS={name:re.compile(rule,re.I) for name,rule in read(CONFIG/'terms.json').items()}
def terms(title,body=''):
    s=positive_methods(title)+' '+positive_methods(body)
    s=re.sub(r'(?<=[\u3400-\u9fff])(?=[A-Za-z])|(?<=[A-Za-z])(?=[\u3400-\u9fff])',' ',s)
    return [n for n,rule in TERMS.items() if rule.search(s)]

def topics(title,body=''):
    title,body=positive_methods(title),topic_abstract(body)
    main=[k for k,r in RULES.items()if r.search(title)]
    extra=[k for k,r in RULES.items()if k not in main and r.search(body)]
    if main and main[0]=='impact':extra=[k for k in extra if k in ('ground','impact','landslide','tsunami','synthesis')]
    return (main+extra)[:6] or ['other']

FOCUS=re.compile(r'earth[- ]?quake|(?:mega)?quake|fault(?:ing)?\b|tremor|seism|foreshocks?|aftershocks?|tsunami|rupture|ground motion|shaking|co[- ]?seismic|afterslip|geodetic|震|海啸|海嘯|断层|断裂|同震|破裂|津波|terremoto|sismo|deprem|gempa bumi|séisme',re.I)
EXCLUDE=re.compile(r'\b(?:earthquake metaphor|political earthquake|electoral earthquake|economic earthquake|solar tsunami|tsunami of (?:orders|disinformation|rumou?rs|misinformation|cases|anxiety|debt|cancer|abuse|covid|data|tweets)|tsunami in the sun|twitter tsunami|financial tsunami|silent tsunami|tsunami waves? in (?:the )?(?:solar|corona)|football earthquake|moonquake)\b',re.I)
IMPACT=re.compile(r'\b(?:victims?|recovery|impact|response|subsidence|evacuation|disaster|displacement|hazards?|damage|survey|liquefaction|landslides?|deformation|slip|faults?)\b|滑坡|形变|变形|位移|断层|液化',re.I)
BROAD={fold(i)for i in 'China|Taiwan|Haiti|Russia|Tibet|Turkey|Turkey earthquake|Türkiye|Venezuela|Venezuelan|Iran|Mexico|Cuba|Chile|Sikkim|Nepal|Colombia|Albania|Morocco|Afghanistan|Costa Rica|Croatia|New Zealand|Ecuador|Myanmar|Burma|Tonga|Fiji|Gansu|Tajikistan|Shumagin|Indian Ocean|Guerrero|Alaska|Japan Trench|Kermadec|East Anatolian|central Italy|Luzon|Japan|Panama|Sabah|Hawaii|Mindanao|Hokkaido|Papua New Guinea|Solomon Islands|Tibet earthquake|Tibetan earthquake|Indonesia|Sumatra|Vanuatu|Puerto Rico|Sanriku|Pakistan|Kamchatka|Fukushima|日本|缅甸|尼泊尔|海地|智利|斐济|摩洛哥|新西兰|土耳其|菲律宾|台湾|东印度洋|委内瑞拉|哥伦比亚|爱琴海|阿富汗|印尼|印度|厄瓜多尔|千岛群岛|北海道|马来西亚|福岛|苏门答腊|巴拿马|汤加'.split('|')}
EXACT_HIST={'tangshan':1976,'唐山':1976,'汶川':2008,'wenchuan':2008,'hualien':2018,'花莲':2018,'fukushima':2011,'福岛':2011}
DOUBLETS={'wharton','venezuela','turkiye','ahar','liuzhou','kerm2011','muradiye2026'}
BROAD.update(map(fold,('Sumatran','苏门达腊','Kashmir','Kuril','Kuriles','Kunlun','昆仑山','Altai','阿尔泰','Southern Peru','Macquarie Island','Samoan','Papua New Guinea','Marmara Sea','Sea of Marmara','Peru','蒙古国','New Caledonia','Mongolia','East Azerbaijan','Banda Sea','班达海','Aegean Sea','Taiwan','Puerto Rico','Marmara','Turkey-Syria','Çin','India','Taiwan earthquake','墨西哥','France','Croatia','Chile','Greece','Japan','Italy','California','Aegean','Kamchatka','Kuril Islands','Kamchatsky','China','Myanmar','Venezuela','Turkey','Türkiye','Alaska','阿拉斯加','蒙古','福岛','堪察加','勘察加','勘察加半岛','堪察加半岛','南太平洋','Pacific','Bougainville')))
BROAD.update(map(fold,('Mizoram','米佐拉姆','Eastern Crete','Bay of Bengal','孟加拉湾','Devon Island','Petermann')))
# Geography alone must not reassign a paper from one large earthquake to a later one.
STRICT_DATE=set(map(fold,('Drake Passage','德雷克海峡','Banda Sea','班达海','Marmara Sea','Sea of Marmara','Taitung','East Azerbaijan')))
# A place name may identify the study area rather than a particular rupture.
# For titles without dates or magnitudes, require an actual named event.
NAMED_HAZARD=r'(?:earth ?quakes?|quakes?|aftershocks?|foreshocks?|main ?shocks?|seismic sequence|tsunamis?|doublet|tremor|temblor|terremot[oi]|sism[oa]|deprem(?:ler)?i?|gempa(?: bumi)?|seisme|disaster)'
# "Earthquake-affected Foo area" and small shocks in a region do not
# identify a rupture. They need event-specific evidence in the source.
REGIONAL_ONLY=re.compile(r'\b(?:earthquake affected [a-z ]{2,50} (?:area|region|basin|province)|'
                         r'(?:small (?:magnitude )?|intermediate depth )earthquakes in (?:the )?[a-z ]{2,50} (?:area|region|basin))\b')

# A regional or historical topic needs positive evidence for a modern
# earthquake. Never use a coincident journal date or an unrelated landmark.
NON_EVENT_NAME=re.compile(r'\b(?:natural mineral earthquakes?|mineral earthquakes? and blasts?)\b')
AREA_STUDY=re.compile(
    r'\b(?:pala?eo ?(?:earthquakes?|tsunamis?)|late holocene|prehistoric|'
    r'historical earthquake damage|[a-z0-9]+ century (?:ce|ad|bce|bc)|'
    r'light to moderate earthquakes|earthquakes in the [a-z ]{2,45} fault zone|'
    r'(?:study|pattern) before major earthquakes in|outer rise normal earthquakes in|'
    r'earthquake and tsunami potential levels?|(?:[1-9][0-9]{2}|1[0-8][0-9]{2}) [a-z]{3,12} [a-z]{3,12} earthquake)\b')
# Some cities in the catalog share names with an entire fault, a country
# subdivision or a long stretch of coast. A regional alias needs corroboration.
REGIONAL_ALIASES={'central chile','kuril trench','sulawesi','western nepal','sea of okhotsk','mexico city'}
HISTORICAL_NAME=re.compile(
    r'\b(?:1[0-8]\d\d) (?:[a-z]{2,20} ){0,4}(?:earthquakes?|tsunamis?|quake|earthquake sequence)\b|'
    r'\b(?:earthquakes?|tsunamis?|quake) (?:of |in )?(?:1[0-8]\d\d)\b|'
    r'(?:公元)?1[0-8]\d\d年.{0,14}(?:地震|海啸)')


# Japanese sources often identify an earthquake by era year only.
ERA_YEARS={name:(base,last) for base,last,names in (
    (1867,45,('明治','meiji')), (1911,15,('大正','taisho')),
    (1925,64,('昭和','showa')), (1988,31,('平成','heisei')), (2018,30,('令和','reiwa'))
) for name in names}
ERA=re.compile(r'(?:(?P<jp>明治|大正|昭和|平成|令和)\s*(?P<n>元|\d{1,2})\s*年|'
               r'\b(?P<en>meiji|taisho|showa|heisei|reiwa)[ -]*(?P<m>\d{1,2})\b)')
def era_years(title):
    result=set()
    for hit in ERA.finditer(fold(title)):
        base,last=ERA_YEARS[hit['jp'] or hit['en']]
        n=hit['n'] or hit['m']
        year=1 if n=='元' else int(n)
        if 1<=year<=last:result.add(base+year)
    return result

# Presence of an entire arc/basin in a paper about many earthquakes or a
# non-seismic tsunami is weak evidence for any one rupture in that region.
REGION_SAMPLES=re.compile(
    r'\b(?:earthquakes? (?:recorded |located )?(?:in|of|near|along|within) (?:the )?(?:[a-z]+ ){0,7}'
    r'(?:subduction zone|seismic zone|district|arc|nuclear power plant)|'
    r'(?:depth distribution|potential maximum magnitude|localization zones?|foreshock areas?) of '
    r'(?:the |strongest |subduction |strong |large )*earthquakes|'
    r'earthquakes (?:in|of) [a-z ]{2,40} region|warning (?:on|of|for) (?:possibility of )?upcoming earthquakes?|'
    r'intermediate depth earthquakes in (?:the )?[a-z ]{2,36} comparison with shallow earthquakes|'
    r'(?:nonseismic|meteorological) tsunami|meteotsunami|tsunami warning from earthquakes)\b|'
    r'气象海啸|気象津波')

def volcano_only(event,p):
    """The May 4 south-flank quake and later summit collapses share a name/year.
    Require affirmative evidence of the flank earthquake at this one location."""
    if event.get('solutions',{}).get('usgs',{}).get('id')!='hv70116556':return False
    source=' '.join(p.get(k,'') or '' for k in ('title','_abstract'))
    return not re.search(r'(?<!\d)6\.[89](?!\d)|(?:0?4(?:th)?[ ,–-]*May|May[ ,–-]*0?4\b|2018[-/]05[-/]04|5月4日)|'
                         r'(?:hawai.?i|kalapana|south(?:ern)?[- ]flank|k.lauea)\s+(?:island\s+)?(?:earthquake\b|rupture\b)|'
                         r'(?:earthquake|rupture) (?:of|on) (?:the )?south(?:ern)? flank|夏威夷.{0,3}地震',source,re.I)

@lru_cache(maxsize=2000)
def _name_pattern(key):
    name=re.escape(key)
    if re.search(r'[\u3400-\u9fff]',key):
        return re.compile(name+r'(?:近海|沿岸|海域|半岛|半島|县|縣|市|区|地方|太平洋沖|冲|沖|强烈|巨大|特大)?(?:特大|巨大|大|强)?(?:地震|海啸|海嘯|余震|震災|震灾|震后|震後|强震|津波|双震|震群|[与和及、][\u3400-\u9fff]{2,6}地震)' if not re.search(r'地震|海啸|海嘯|津波|余震|强震',key) else name)
    return re.compile(r'\b(?:'+name+r'(?: (?:oki|islands?|peninsula|bay|coast|pacific ocean|turkiye|turkey|greece|japan|china|nepal|indonesia|iran|italy|syria|region|centered|centred|and wenchuan|seismic|great|mega|megathrust|subduction|intraslab|strong|major|destructive|twin|damaging|reverse|normal|hasar|offshore|strike slip|swarm|large|deadly|double|catastrophic|induced|devastating)){0,2} '+NAMED_HAZARD+
                      r'|'+NAMED_HAZARD+r'(?: (?:and tsunami|centered|centred|in|of|at|de|del|di|da|near|off|on|around|the|coast|island|struck|hit|affected|impacted|north|south|east|west|northern|southern|northeast|northwest|north eastern|province|city|merkezli|kota|kabupaten|wilayah|bencana)){0,4} '+name+r')\b')
def named_hazard(ts,key):
    if key.isascii() and re.search(r'\b(?:earthquake|tsunami|foreshock|aftershock|quake|doublet)\b',key):return True
    if _name_pattern(key).search(ts):return True
    if key.isascii() and re.search(r'\b'+re.escape(key)+r' and (?:[a-z]+ ){1,3}earthquakes\b',ts):return True
    # Impacts or measurements explicitly tied to an event can precede a
    # locality by more than one adjective. Exclude generic regional hazard.
    if key not in BROAD and key not in STRICT_DATE and len(key)>=4:
        around=ts[max(0,ts.find(key)-85):ts.find(key)+len(key)+65]
        return bool(re.search(r'\b(?:post ?(?:tsunami|earthquake|quake)|(?:after|following|during|since|pasca) (?:the |a |an |bencana )?(?:[\w]+ ){0,3}(?:earthquakes?|tsunami|gempa)|(?:earthquake|tsunami) (?:victims|survivors|recovery|damage|reconstruction|demolition))\b',around))
    return False

def region_aliases(e):
    """Coarse regional terms are only used with a date or a distinctive magnitude."""
    s=e['solutions'];place=s.get('usgs',{}).get('place','')
    em=s.get('emsc',{}).get('place','')
    cn=s.get('cenc',{}).get('place','')
    words=set()
    for term in (em,place):
        term=re.sub(r'^\d+(?:\.\d+)?\s*km [NWSE]+ of |^\d{4}\s+|\s+Earthquake$', '',term,flags=re.I)
        for word in term.split(','):
            a=fold(word)
            if len(a)>=4:words.add(a)
    for w in ('Kuril','Kamchatka','Izu Islands','Kermadec','Loyalty Islands','Vanuatu','Tonga','Fiji','Banda Sea','Samoa','Solomon Islands','New Britain','South Sandwich','California','Alaska','Alaska Peninsula','Aleutian','Fox Islands','Rat Islands','Honshu','Hokkaido','Kyushu','Bonin','Ogasawara','Java','Flores','Sulawesi','Sumatra','Mindanao','Luzon','Taiwan','Peru','Chile','Mexico','Ecuador','Tibet','Yunnan','Sichuan','Xinjiang','Qinghai','Xizang','Bijie','Molucca Sea','Halmahera','Bismarck Sea','Sunda Strait','New Ireland'):
        if fold(w) in fold(place+' '+em):words.add(fold(w))
    if re.search('Turkey',place+' '+em,re.I):words.add('turkiye')
    if cn:
        if 2<=len(cn)<=8:words.add(cn)
        for w in REGIONS+['太平洋','日本','汤加','智利','俄罗斯','阿根廷','巴布亚新几内亚','菲律宾','委内瑞拉','瓦努阿图','千岛群岛','阿留申','所罗门群岛','基隆','花莲','台东','宜兰','南投','屏东','台南','嘉义','南海','阿拉斯加','斐济','秘鲁','勘察加','堪察加','土耳其','希腊','印尼','印尼苏门答腊','苏门答腊','新西兰','意大利','北海道','九州','本州','伊朗']:
            if w in cn:words.add(w)
    return words-{'new south wales','continental','southern','eastern','central','western','northern','near the coast','china','中国','南海','太平洋','西部','near east coast','north','south','islands','offshore','海域','云南省'}

NUMBER=r'([4-9]\s*[.．]\s*\d)'
MAG=re.compile(r'(?:(?<![a-z])m(?:agnitude|[\s_]*[wsbl]w?|ww)?[\s=~:≈_-]*|震级\s*)'+NUMBER+r'|'+NUMBER+r'\s*级',re.I)
YEAR=re.compile(r'(?<![\d.])(?:19\d\d|20[0-3]\d)(?!\d|\s*(?:(?i:km|hz)\b|m\b(?!\s*(?:[wW]\s*)?[4-9](?:\.|\s+)\d)|公里|千米|米|千帕|个测站))')
IGNORE_LOCATION={'地区','附近','海域','交界','西藏','台湾','新疆','青海','四川','海西','云南','中国','甘肃','西部','东部','南部','北部','平原','本州','沿岸','东北','西南','大陆','北海','西北','二连','东海','海峡','内蒙古','南海','伊朗','地震','中部','福岛','缅甸','智利','印度','日本','土耳其','海地','秘鲁','汤加','斐济','台湾海峡','巴基斯坦','中美洲','海北','共和','和田','门源地区','自治区','直辖区','阿克苏','唐山','南投','花莲','宜兰','台东','花蓮','九寨沟地区','四川盆地'}
@lru_cache(20000)
def pinyin(s):return ''.join(lazy_pinyin(s)).lower()
def aliases(e):
    vs=e['solutions']; cn=vs.get('cenc',{}).get('place','')
    en=vs.get('usgs',{}).get('place','')
    region=vs.get('emsc',{}).get('place','')
    words=set()
    city=re.search(r'\bkm [NWES]+ of ([^,]+),',en)
    if city and len(city[1])>=4:words.add(city[1])
    if cn and e['cn']:
        a=re.sub('自治区|省|壮族|回族|蒙古族|维吾尔|自治州|自治县|海域|附近|交界|地区|近海|特别行政区|以[东西南北]|境内',' ',cn)
        for reg in REGIONS:
            if a.startswith(reg):a=a[len(reg):];break
        for word in re.split('[县州市区盟旗、，,\\s.]+',a):
            if 2<=len(word)<=6 and word not in IGNORE_LOCATION and not word.endswith(('族','岛屿')):
                words.add(word)
                if len(pinyin(word))>=5:words.add(pinyin(word))
    if region and ',' in region and len(region.split(',')[0].split())<=2:words.add(region.split(',')[0])
    return {fold(x) for x in words if x and len(x)>1 and x not in IGNORE_LOCATION and fold(x) not in BROAD and fold(x) not in ('north','south','central','northern','western','eastern','southern','taiwan region','east','west','china','india','japan','mexico','honshu','offshore','near east','kyushu','new guinea','tibet','haiti region','hokkaido','gansu','sichuan','yunnan','qinghai','xinjiang','southeast','eastern sichuan','western sichuan','southern xinjiang','northern xinjiang','eastern xizang','western xizang','southern qinghai','northern qinghai','central turkey')}
def day_variants(e):
    # Longitude assigns UTC-12 to Tonga, but local publications use UTC+13.
    # Only apply civil time when the catalogue explicitly names the island group.
    utc=asdate(e['t'])
    local=utc.astimezone(BJ) if e['cn']else utc+timedelta(hours=round(e['lon']/15))
    if abs(e['lon'])>162 and e['lat']<0:
        from zoneinfo import ZoneInfo
        place=' '.join(x.get('place','')for x in e['solutions'].values())
        for key,zone in (('Tonga|汤加','Pacific/Tongatapu'),('Fiji|斐济','Pacific/Fiji'),('Kermadec|克马德克|New Zealand|新西兰','Pacific/Auckland')):
            if re.search(key,place,re.I):
                local=utc.astimezone(ZoneInfo(zone));break
    times=[utc,local]
    return sorted(set(t.date().isoformat() for t in times))
MONTHS={datetime(2000,m,1).strftime('%b').lower():m for m in range(1,13)}
_MONTH='(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)'
_FULL_DATES=re.compile(rf'(?<!\d)(?<!\d\.)(?:(20\d\d)\s*[./年-]\s*(\d{{1,2}})\s*[./月-]\s*(\d{{1,2}})日?|(\d{{1,2}})(?:st|rd|th|nd)?[\s-]+({_MONTH})[.,\s-]+(20\d\d)|(?<![a-z])({_MONTH})[.\s-]+(\d{{1,2}})(?:st|rd|th|nd)?[,\s-]+(20\d\d))(?!\d)',re.I)
_NUMERIC_DATE=re.compile(r'(?<![\d.])(\d{1,2})([./-])(\d{1,2})\2(20\d\d)(?!\d)')
def explicit_dates(title):
    values=set()
    # 25.04.2015 and 04/25/2015 identify the same day. Do not guess 04/05.
    for a,_,b,y in _NUMERIC_DATE.findall(title):
        day,month=int(a),int(b)
        if day<=12 and month<=12 and day!=month:continue
        if month>12:day,month=month,day
        try:values.add(datetime(int(y),month,day).date().isoformat())
        except ValueError:continue
    # Expand dates such as "26 and 30 October 2016" and "24 August and 30 October 2016".
    earlier=re.compile(r'(?<![\d.])(\d{1,2})(?:st|nd|rd|th)?(?:\s+('+_MONTH+r'))?\s*(?:[-‐–—]|and|&)\s*(\d{1,2})(?:st|nd|rd|th)?\s+('+_MONTH+r')[,\s]+(20\d\d)',re.I)
    for d,m,_,mo,y in earlier.findall(title):
        try:values.add(datetime(int(y),MONTHS[(m or mo).lower()[:3]],int(d)).date().isoformat())
        except (ValueError,KeyError):continue
    for yy,mm,dd,d1,m1,y1,m2,d2,y2 in _FULL_DATES.findall(title):
        try:
            year=int(yy or y1 or y2);day=int(dd or d1 or d2)
            month=int(mm) if mm else MONTHS[(m1 or m2).lower()[:3]]
            values.add(datetime(year,month,day).date().isoformat())
        except (ValueError,KeyError):continue
    return values

_SPAN=re.compile(
    rf'\b(?:seismic|earthquake) (?:sequence|swarm)s? (?:of |from |during )?'
    rf'\d{{1,2}}(?:st|nd|rd|th)?(?:\s+{_MONTH})?(?:\s+20\d\d)?\s*(?:[-‐–—]|to)\s*'
    rf'\d{{1,2}}(?:st|nd|rd|th)?\s+{_MONTH}[,\s]+20\d\d\b',re.I)

def sequence_interval(title,dates):
    """Use only an interval explicitly naming a sequence, never an observation window."""
    if len(dates)!=2 or not (m:=_SPAN.search(title)):return None
    if explicit_dates(m.group().replace(' to ','–'))!=dates:return None
    return min(dates),max(dates)

# Use a full origin date with a specific place before resolving an ambiguous
# same-year name. Images, field visits and comparison studies can describe
# dates other than the event, so never reject on a bare date alone.
def shared_date(title):
    return re.search(r'\d\s*(?:[-‐–—]|and|与|和|、|&)\s*\d{1,2}(?:st|nd|rd|th)?\s*(?:'+_MONTH+r'\b|日)|\b(?:and|or)\s+(?:'+_MONTH+r')\s+\d{1,2}\b',title,re.I)

def direct_date(title,dates):
    if len(dates)!=1 or shared_date(title):return False
    if re.search(r'triggered by|comparison|comparing|compare|following the|interaction|implications? for|from .{1,30} to |catalog(?:ue)?|data taken|photogrammetric|imagery|对比|比较|触发|诱发|发震前后|期间|影像',title,re.I):return False
    return True

def date_describes_origin(title):
    """A report date may be a survey date. Require a direct origin phrase."""
    for m in (*_FULL_DATES.finditer(title),*_NUMERIC_DATE.finditer(title)):
        left=title[max(0,m.start()-100):m.start()].lower()
        right=title[m.end():m.end()+95].lower()
        if re.search(r'(?:\b(?:earthquake|tsunami|main[- ]?shock|aftershock)\s+(?:(?:that )?(?:occurred|struck|took place)\s+)?(?:on|of)|(?:主震|地震|海啸)发生[于在])\s*$',left):
            return True
        if re.match(r'^[ ,:]+(?:the )?(?:m[wbs]?\s*\d(?:\.\d)?\s+)?(?:[a-z-]+ ){0,4}(?:earthquake|main[- ]?shock|tsunami)\b|^.{0,18}(?:地震|海啸)',right):
            if not re.search(r'\b(?:acquisitions?|survey|fieldwork|image|satellite pass|collected|sampling|mapped|fetched|visited|presented|retrieved|delivered)\b|采集|调查|观测于',left):
                return True
    return False

def contradicts_place_link(p,index):
    """Only replace a weak old link on explicit, contradictory origin evidence.
    A field visit, acquisition date, comparison, or incomplete abstract is neutral.
    """
    ab=(p.get('_abstract') or '')[:2500]
    if not ab or not p.get('events') or set(p.get('proof',()))!={'标题地名'}:return False
    dates=explicit_dates(ab)
    if len(dates)!=1 or shared_date(ab):return False
    if any(n not in index.days or any(d in dates or d[:4] in ab for d in index.days[n])
           for n in p['events']):return False
    if re.search(r'\b(?:comparison|compared|another earthquake|earlier earthquake|historical earthquake)\b|对比|比较|另一次地震|历史地震',ab,re.I):return False
    for match in (*_FULL_DATES.finditer(ab),*_NUMERIC_DATE.finditer(ab)):
        if explicit_dates(match.group())!=dates:continue
        before=ab[max(0,match.start()-100):match.start()]
        after=ab[match.end():match.end()+100]
        if re.search(r'(?:\b(?:earthquake|main[- ]?shock)\s+(?:(?:occurred|struck|took place)\s+)?(?:on|of)|(?:主震|地震)发生[于在])\s*$',before,re.I):return True
        if re.match(r'^(?:[ ,]+(?:an? |the )?(?:M[wbs]?\s*\d(?:\.\d)?\s+)?(?:[a-z-]+ ){0,3}(?:earthquake|main[- ]?shock)\s+(?:struck|occurred|hit)\b|[，, ]*[^。，；;]{0,18}发生[^。，；;]{0,10}地震)',after,re.I):return True
    return False

@lru_cache(8000)
def _calendar_pattern(day):
    y,m,d=map(int,day.split('-'));mo=datetime(y,m,d).strftime('%b').lower()
    return re.compile(rf'(?<!\d)(?:0?{d}(?:th|rd|st|nd)?\s+{mo}[a-z]*|{mo}[a-z]*\s+0?{d}(?!\d)|0?{m}月\s*0?{d}日|{y}[./-]0?{m}[./-]0?{d}(?!\d))',re.I)
def dayMatch(text,days):
    return any(_calendar_pattern(day).search(text) for day in days)
def matchesmag(e,mags):
    return any(abs(a['m']-m)<=.205 for a in e['solutions'].values()for m in mags)
def mags(s):return {float(re.sub(r'\s','',a or b).replace("．","."))for a,b in MAG.findall(s)}
def near_year(s,key,year):
    # A later review date must not turn a 2004 Sumatra study into a 2012 one.
    if str(year) not in s:return False
    for m in re.finditer(re.escape(key),s):
        candidates=[]
        for a in YEAR.finditer(s,max(0,m.start()-66),m.end()+66):
            gap=max(0,a.start()-m.end(),m.start()-a.end())
            candidates.append((gap,int(a[0])))
        if not candidates:continue
        nearest=min(d for d,_ in candidates)
        if any(y==year and d<=nearest+2 for d,y in candidates):return True
    return False
def review_example(title,abstract,key):
    """A review using a named disaster as an introductory example is topical."""
    if not re.search(r'\b(?:review|overview|survey of)\b|综述|研究进展',title+' '+abstract[:600],re.I):
        return False
    mentions=[s for s in re.split(r'(?<=[.?!])\s+|[。！？]',abstract) if key in fold(s)]
    if len(mentions)!=1:return False
    sentence=fold(mentions[0])
    prefix=sentence[:sentence.index(key)]
    if not re.search(r'\b(?:such as|for example|for instance|e g)\b.{0,85}$|(?:例如|比如|诸如).{0,40}$',prefix):
        return False
    return not re.search(r'\b(?:we|our)\b|\b(?:modelled|modeled|simulated|inverted|reconstructed|validated|analysed|analyzed|tested|benchmark)\b|本文|反演|模拟了|验证了',sentence)

class Index:
    def __init__(self,events):
        self.e={e['id']:e for e in events}
        self.c={c['id']:c for c in cases()}
        self.leads={}
        self.associations=read(CONFIG/'associations.json',{})
        self.context_only=read(CONFIG/'subject-only.json',{})
        if self.context_only.keys() & self.associations.keys():
            raise ValueError('Conflicting manual earthquake attribution')
        self.byname=defaultdict(dict);self.series=defaultdict(list)
        self.days={};self.local=defaultdict(set);self.special={}
        self.bykey={}
        for i,e in self.e.items():
            self.days[i]=day_variants(e)
            for v in e['solutions'].values():self.bykey[v['id']]=i
            c=self.c.get(e.get('key'))
            if c:
                self.special[i]=c
                if series:=c.get('series'):self.series[series].append(i)
                for a in c['aliases']:
                    if a:self.byname[fold(a)][i]='broad' if fold(a)in BROAD else 'specific'
            solutions=e['solutions']
            near=solutions.get('usgs',{}).get('place','')
            town=re.search(r'\bkm [NWES]+ of ([^,]+),',near)
            cn=solutions.get('cenc',{}).get('place','')
            for a in aliases(e):
                self.byname[a].setdefault(i,'auto')
                # Unique local names can be recognized immediately, before an editor adds aliases.
                if (town and len(a)>=5 and a==fold(town[1])) or (e['cn'] and re.search('[县市区旗]',cn)
                    and (a in cn or (len(a)>=5 and a in pinyin(cn)))):
                    self.local[a].add(i)
            for a in region_aliases(e):self.byname[a].setdefault(i,'region')
        self.dated=defaultdict(set)
        for agency_id,labels in read(CONFIG/'dated.json',{}).items():
            i=self.bykey.get(agency_id)
            if not i:continue
            for label in labels.split('|'):
                a=fold(label)
                self.dated[a].add(i)
                self.byname[a].setdefault(i,'dated')
        import ahocorasick
        self.trie=ahocorasick.Automaton()
        for a,v in self.byname.items():
            if a and len(a)>=2:self.trie.add_word(a,a)
        self.trie.make_automaton()
    def candidates(self,s):
        for j,w in self.trie.iter(s):
            if w[0].isascii() and (j-len(w)>=0 and s[j-len(w)].isalpha() and s[j-len(w)].isascii() or j+1<len(s) and s[j+1].isalpha()and s[j+1].isascii()):continue
            yield w
    def product_match(self,p):
        """Handle sparse titles like '2026 Baqing InSAR and Offset data'.

        Dates in radar metadata often describe acquisitions rather than
        origin times. A place and year alone only qualify for rechecking.
        """
        if not leads.instrument_data(p):return {}
        title=p['title']; years=set(YEAR.findall(title)); mm=mags(title)
        if len(years)!=1 or len(mm)>1:return {}
        candidates=set();specific=set()
        for name in self.candidates(fold(title)):
            for n,level in self.byname[name].items():
                if level!='specific' and not (level=='auto' and n in self.local[name]):continue
                if self.e[n]['t'][:4] not in years or p['date']<self.days[n][0][:len(p['date'])]:continue
                if mm and not matchesmag(self.e[n],mm):continue
                candidates.add(n)
                if level=='specific':specific.add(n)
        if len(candidates)==1 and mm and re.search(r'\bM(?:w|s|b)?\s*[:=]?\s*[4-9]|[4-9][.．]\d级',title,re.I):
            return {next(iter(candidates)):'标题地名 · 年份 · 震级'}
        # When a local name also matches multiple smaller shocks, keep
        # only curated place aliases as pointers. No event is assigned.
        if specific:candidates=specific
        if len(candidates)<=2:
            for n in sorted(candidates):leads.consider(self.leads,p,self.e[n])
        return {}

    def assign(self,p):
        # A benchmark mentioned to give scale need not be an analysed event.
        if p.get('id') in self.context_only:return {}
        verified=self.associations.get(p.get('id'))
        if verified and all(k in self.bykey for k in verified):
            return {self.bykey[k]:'震例核对' for k in verified}
        title=p['title'];ab=p.get('_abstract','')[:2500]
        if EXCLUDE.search(title):return {}
        known_doublet=False
        if not (FOCUS.search(title+' '+ab[:850]) and (FOCUS.search(title)or IMPACT.search(title)or FOCUS.search(ab[:320]))):
            # Some papers use only a geographic name and “doublet”. Accept this
            # shorthand only for aliases in an already curated earthquake pair.
            if not re.search(r'\bdoublets?\b',title,re.I):return self.product_match(p)
            if not any(self.special.get(n,{}).get('series') in DOUBLETS and (kind=='specific' or key=='kermadec')
                       for key in self.candidates(fold(title)) for n,kind in self.byname[key].items()):return {}
            known_doublet=True
        ts=fold(title);body=fold(ab[:1100])
        names=set(self.candidates(ts));ba=set(self.candidates(body))
        if not(names or ba):return {}
        ty=set(map(int,YEAR.findall(title)))|era_years(title);tm=mags(title)
        exact=explicit_dates(title)
        ty.update(int(d[:4]) for d in exact)
        # A multi-year swarm is a region and interval, not evidence for a
        # main shock that happens to have a matching catalogue alias.
        regional_swarm=bool(len(ty)>1 and re.search(r'\bswarms?\b|震群|群震',title,re.I)
            and not re.search(r'\b(?:preceding|triggered by|aftershocks?|main ?shocks?|(?:large|great|major) earthquakes?)\b|主震|余震|大地震',title,re.I))
        # A magnitude range can denote two shocks even when only the first
        # value carries a scale, e.g. Mw 7.5–7.8.
        if tm:
            for x,y in re.findall(r'(?:m(?:w|s|b|agnitude)?\s*[=:]?\s*)([4-9]\.\d)\s*[-‐–—/]\s*([4-9]\.\d)(?!\d)',title,re.I):
                if float(x)in tm:tm.add(float(y))
        focus=direct_date(title,exact)
        span=sequence_interval(title,exact)
        year=int(p['date'][:4])
        result={};evidence={};priority={}
        for key in sorted(names|ba,key=lambda a:(-len(a),a)):
            in_t=key in names
            if not in_t and review_example(title,ab,key):continue
            parts=ts if in_t else body
            matches=[]
            for i,level in self.byname[key].items():
                event=self.e[i];days=self.days[i];y=int(days[0][:4])
                if span and not any(span[0]<=d<=span[1] for d in days):continue
                if volcano_only(event,p):
                    leads.consider(self.leads,p,event)
                    continue
                if year<y or p['date']<days[0][:len(p['date'])]:continue
                if ty and y not in ty and (in_t or not names or tm or max(ty)<2000):continue
                if (not exact and not tm and y not in ty and
                        re.search(r'(?i)\b(?:real[- ]time )?(?:earthquake|seismicity) monitoring (?:in|across|using)\b',title)
                        and re.search(r'(?i)\b(?:following|after)\b.{0,84}\bearthquake.{0,145}\b(?:built|established|installed)\b',ab[:370])):
                    continue
                fixed=in_t and i in self.dated.get(key,()) and bool(exact.intersection(days))
                if level=='dated' and not fixed:continue
                if fixed:
                    level='specific'
                    # On the same day, a named, clearly distinct second
                    # shock must not be overridden by a broad country alias.
                    if 'turkiye'==self.special.get(i,{}).get('series') and len(tm)==1:
                        other=[n for n in self.series['turkiye'] if n!=i]
                        if any(abs(self.e[n]['m']-next(iter(tm)))<.06 and abs(event['m']-next(iter(tm)))>.2 for n in other):continue
                if not in_t and names and any(k in self.byname and any(t in ('broad','specific')for t in self.byname[k].values())for k in names):continue
                yr=(y in ty if in_t else False)or near_year(body,key,y)or (in_t and str(y) in body[:240])
                # Source studies of regional aftershocks often identify their
                # parent only in the methods sentence, well past the lead.
                parent=False
                if in_t and level=='specific' and ab and not ty and not tm and REGION_SAMPLES.search(ts):
                    for segment in re.split(r'(?<=[.?!])\s+|[。！？]',ab):
                        if (str(y) in segment and re.search(r'\b(?:aftershocks?|main ?shocks?)\b|余震|主震',segment,re.I)
                                and matchesmag(event,mags(segment)) and key in fold(segment)):
                            parent=yr=True
                            break
                if ty and len(ty)>1 and in_t and not near_year(ts,key,y):continue
                if not in_t and not near_year(parts,key,y):continue
                if level in ('auto','region') and not yr:continue
                if (event['t'].startswith('2004-12-26') and event['m']<7 and not matchesmag(event,tm)
                        and re.search(r'(?i)sumatra|aceh|andaman|苏门答腊|安达曼|印度洋海啸',title)):
                    continue
                if level=='region' and (not in_t or not ty or (not tm and not re.search(r'[0-9]月|[a-zA-Z]{3,}[., -]+[0-9]|[0-9] [a-zA-Z]{3,}|20\d\d[./-]',title))):continue
                if not yr and (level=='broad' or year>y+6 or not in_t or key in EXACT_HIST):continue
                if not yr and YEAR.search(ab[:380]):continue
                if not in_t and FOCUS.search(ab[:700]) is None:continue
                if level=='broad' and not in_t and (parts.find(key)>300 or not FOCUS.search(title)):continue
                if level=='broad' and in_t and not ty and key not in ba and not tm:continue
                if level=='specific' and not yr and not FOCUS.search(title)and not tm:continue
                title_day=fixed or bool(exact.intersection(days)) or dayMatch(title,days)
                day=title_day or dayMatch(ab[:340],days)
                mag=parent or matchesmag(event,tm)
                if regional_swarm and not (title_day or mag or
                        (day and matchesmag(event,mags(ab[:340])))):
                    continue
                # "Baqing Aftershock and Focal Mechanism Catalog" denotes
                # a sequence, not independent evidence about one large aftershock.
                if (p.get('kind')=='data' and not mag and not day and
                        re.search(r'\baftershocks?\b|余震',key) and
                        re.search(r'catalog(?:ue)?\b|目录|目錄',ts) and
                        any(self.e[n]['m']>event['m'] and self.e[n]['t'][:4]==str(y)
                            for n in self.series.get(self.special.get(i,{}).get('series'),()))):
                    continue
                # Never transfer undated Aceh reconstruction literature (often the
                # 2004 tsunami) to the 2012 strike-slip doublet. A small shock
                # discovered through a paper also needs independent evidence for
                # each subsequent work, even if a local alias is now curated.
                if not yr and not mag and not day:
                    if REGION_SAMPLES.search(ts):continue
                    if ab:
                        # Exact dates in a longer abstract can contradict a yearless title.
                        dates=explicit_dates(ab)
                        if dates and not dates.intersection(days) and str(y) not in ab:continue
                    if self.special.get(i,{}).get('series')=='wharton':continue
                    if key in ('mineral','mineral earthquake') and NON_EVENT_NAME.search(ts):continue
                    if key in REGIONAL_ALIASES or AREA_STUDY.search(ts) or HISTORICAL_NAME.search(ts):
                        if in_t and not tm and not exact:leads.consider(self.leads,p,event)
                        continue
                    if REGIONAL_ONLY.search(ts):
                        if not (re.search(r'aftershocks?|foreshocks?|main ?shock|余震|前震|主震',body)
                                and str(y) in body and matchesmag(event,mags(ab[:1100]))):
                            if in_t:leads.consider(self.leads,p,event)
                            continue
                    if not named_hazard(ts,key) or (event.get('discovered') and event['m']<5.5):
                        if in_t and not tm and not exact:leads.consider(self.leads,p,event)
                        continue
                if event.get('discovered') and not day and not mag:
                    if not (in_t and yr and named_hazard(ts,key)):
                        if in_t and not tm and not exact:leads.consider(self.leads,p,event)
                        continue
                if tm and not mag and not day and not (level=='specific' and yr and any(abs(event['m']-m)<.46 for m in tm)):continue
                if level=='auto' and not (mag or day):
                    # Omit ambiguous cities, competing shock sequences, reviews, and mismatched dates.
                    if not (in_t and ty=={y} and not tm and i in self.local[key] and near_year(ts,key,y)):continue
                    if sum(self.e[z]['t'][:4]==str(y) for z in self.byname[key])!=1:continue
                    if re.search(r'\d{1,2}月\s*\d+日|\b\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)',title,re.I):continue
                    if not re.search(re.escape(key)+r'(?:.{0,13}(?:quake|地震|震群|余震|tsunami|海啸))|(?:earthquake|tsunami)(?: near| in| of)? '+re.escape(key)+r'\b',ts):continue
                if level=='region':
                    if len(tm)>1 and len(ty)<2:continue
                    if not (day or (mag and event['m']>=6.4 and max(tm)>=6.4)):continue
                    if not day and (key in STRICT_DATE or not near_year(ts,key,y)):continue
                    if not day and (max(abs(event['m']-m)for m in tm)>.21 or len(ty)>1):continue
                    if not day and any(abs(self.e[z]['m']-event['m'])<.45 and z!=i and self.e[z]['t'][:4]==str(y)for z in self.byname[key]):continue
                    if not tm and (not day or event['m']<5.5):continue
                if day and not mag and tm and not any(abs(event['m']-m)<.55 for m in tm):continue
                if level=='specific' and key in STRICT_DATE and not (mag or day):continue
                if level=='broad' and not (day or mag or (in_t and y in ty and (FOCUS.search(title) or (known_doublet and self.special.get(i,{}).get("series") in DOUBLETS)))):continue
                if level=='specific' and (key in ('fukushima','福岛','japan trench','sanriku','sagaing','east anatolian','石川','bogo','ciudad')) and not yr:continue
                if not yr and len({self.e[z]['t'][:4]for z in self.byname[key]if z in self.special and self.byname[key][z]=='specific' and int(self.e[z]['t'][:4])<=year})>1 and not (mag or day):continue
                if not yr and not mag and not day and (len(key)<=2 and not re.search(re.escape(key)+'.{0,14}(?:震|断裂)',title)):continue
                score=5*fixed+2*title_day+(5 if in_t else 2)+(3 if level=='specific' else 1 if level=='broad' else 0)+3*yr+4*day+3*mag
                matches.append((score,i,('标题' if in_t else '摘要')+'地名'+(' · 年份' if yr else '')+(' · 震级' if mag else '')+(' · 日期' if day else '')))
            if not matches:continue
            matches.sort(reverse=True)
            if in_t and len(exact)>1:
                # Two dates sharing one name often denote distinct shocks.
                # Do not break a same-day tie by internal catalogue ID.
                dated={}
                for score,n,why in matches:
                    if n in self.dated.get(key,()):
                        for d in exact.intersection(self.days[n]):dated.setdefault(d,[]).append((score,n,why))
                if len(dated)>=2:
                    for group in dated.values():
                        score,n,why=group[0]
                        if len(group)>1 and group[1][0]==score:continue
                        if score>priority.get(n,0):priority[n]=score;result[n]=why;evidence[n]=key
                    continue
            value,i,how=matches[0]
            if len(matches)>1 and matches[1][0]==value:
                # Include all identified members only for explicit series studies with a unique sequence name.
                tied=[(n,w)for val,n,w in matches if val==value]
                which={self.special.get(n,{}).get('series')for n,_ in tied}
                if which=={'yinchuan2025'} and in_t and ty=={2025} and not (exact and not exact.intersection(self.days[i])):
                    # Both USGS magnitudes round to 4.8. Only an explicit
                    # domestic magnitude or a district can identify a single
                    # event. A shared city/date alone is ambiguous.
                    domestic={n:self.e[n]['solutions'].get('cenc',{}).get('m') for n,_ in tied}
                    chosen={n for n,m in domestic.items() if m in tm}
                    pair=re.search(r'双震|两次地震|两场地震|doublet|twin earthquakes|both earthquakes',title,re.I)
                    if not tm and pair:chosen=set(domestic)
                    if len(chosen)==1 and (not chinese(title) or re.search(r'\bM(?:w|b)\s*\d',title,re.I)):chosen.clear()
                    if any(d in ts for d in ('金凤','永宁','jinfeng','yongning')) and len(chosen)==1:chosen.clear()
                    for n,w in tied:
                        if n in chosen:priority[n]=value;result[n]=w;evidence[n]=key
                    continue
                if (len(which)==1 and next(iter(which))in ('perudeep','moro','newbritain','drake','makira','kerm2011','muradiye2026') and in_t and len(ty)==1
                    and re.search(r'cluster|doublet|triplet|quadruplet|earthquakes|tsunamis|双震|震群|序列',title,re.I)
                    and (key not in BROAD or re.search('deep|doublet|twin|深源|双震',title,re.I))):
                    for n,w in tied:
                        priority[n]=value;result[n]=w;evidence[n]=key
                    continue
                if in_t and len(ty)==2 and re.search(r'(?<!\d)20\d{2}\s*(?:年)?\s*(?:and|与|和|、|&)\s*20\d{2}',title,re.I):
                    pair=[(n,w)for val,n,w in matches if val==value and self.byname[key][n]=='specific']
                    if len(pair)==2 and {int(self.days[n][0][:4])for n,_ in pair}==ty:
                        for n,w in pair:
                            priority[n]=value;result[n]=w;evidence[n]=key
                continue
            if value>priority.get(i,0):
                priority[i]=value;result[i]=how;evidence[i]=key
        # Some authors model the entire sequence as one rupture. Retain
        # both catalogue entry points without deciding between source models.
        pair=self.series.get('venezuela',[])
        if (len(pair)==2 and ty=={2026} and names.intersection({'venezuela','venezuelan','委内瑞拉','委瑞内拉'})
            and (not exact or any(exact.intersection(self.days[n])for n in pair))
            and (tm.intersection({7.5,7.6,7.7}) or re.search(r'doublet|twin earthquakes|双震|级联破裂',title+' '+ab[:380],re.I))
            and re.search(r'earthquakes?|rupture|coseismic|tsunami|地震|破裂|同震|海啸',title,re.I)):
            combined=re.search(r'doublet|twin earthquakes|cascade|sustained|single .{0,16}event|joint rupture|sequence|双震|级联|连续破裂',title+' '+ab[:580],re.I)
            if combined or 7.6 in tm:
                for n in pair:result.setdefault(n,'双震序列 · 共同研究')
            elif not result:
                result[max(pair)]='标题地名 · 年份 · 震级'
        if not result:return {}
        if (focus or (len(exact)==1 and re.search('(?:for|of) the .{0,45}earthquake',title,re.I))) and len(ty)==1:
            anchored={i for i in result if exact.intersection(self.days[i])}
            if anchored:
                # An identical place can refer to the area damaged by an
                # earlier earthquake or to a later earthquake in that area.
                result={i:how for i,how in result.items() if i in anchored}
                evidence={i:key for i,key in evidence.items() if i in anchored}
            elif (p.get('kind') not in ('data','report') or date_describes_origin(title)) and not any(dayMatch(title,self.days[i]) for i in result):
                # Discard strongly conflicting dates, keeping one day of
                # tolerance for older metadata with uncertain time zones.
                day=datetime.fromisoformat(next(iter(exact)))
                if all(abs((day-datetime.fromisoformat(d)).days)>1 for i in result for d in self.days[i]) and re.search(r'(?:earthquake|tsunami|mainshock|aftershock|地震|余震|海啸)',title,re.I):
                    return {}
        # A broad doublet reference without a single focal magnitude indexes both events.
        for i in list(result):
            if i not in evidence:continue
            series=self.special.get(i,{}).get('series')
            if series in DOUBLETS and len(self.series[series])>1:
                evs=self.series[series]
                group=bool(re.search(r'doublet|twin |sequence|earthquakes|双震|地震序列|([两双]次)',title,re.I))
                broad=evidence[i] in BROAD or evidence[i] in ('kahramanmaras','turkey syria','turkiye syria','土叙','卡赫拉曼马拉什','wharton basin','liuzhou','liunan','柳州','柳南','ahar','varzaghan','ahar varzaghan')
                # Cross-date pairs need a positive sequence marker. A title on just one
                # day's shock must remain linked to that solution only.
                if series in ('kerm2011','muradiye2026'):
                    broad=bool(re.search(r'doublet|twin earthquakes|双震',title,re.I))
                    group=broad
                if series=='turkiye' and evidence[i] in ('hatay','antakya','antioch','哈塔伊') and exact.intersection(self.days[i]):
                    broad=True
                if (group and (broad or len(tm)>1))or (broad and not tm and i==min(evs)):
                    for other in evs:
                        if other not in result:result[other]='双震序列 · 共同研究'
        # In 2023 Hatay was both an area affected on 6 February and the
        # source of a separate earthquake on 20 February. Do not infer the
        # latter merely from where a damage survey was conducted.
        hatay=self.bykey.get('us6000jqcn')
        turkiye=self.series.get('turkiye',[])
        if hatay in result and len(turkiye)==2:
            lead,second=sorted(turkiye)
            context=title+' '+ab[:900]
            dates=fold(context)
            sizes=mags(context)
            early=dayMatch(context,self.days[lead]) or bool(sizes&{7.4,7.5,7.6,7.7,7.8,7.9}) or re.search(r'kahramanmaras|pazarcik|elbistan|(?<!\d)0?6 subat\b|卡赫拉曼马拉什|双震',dates)
            late=dayMatch(context,self.days[hatay]) or bool(sizes&{6.3,6.4,6.5}) or re.search(r'\b20 subat\b|\bdefne earthquake\b',dates)
            if early and not late:
                result.pop(hatay)
                if not set(turkiye).intersection(result):
                    result[lead]='双震序列 · 共同研究';result[second]='双震序列 · 共同研究'
            elif not early and not late:
                result.pop(hatay)
                if not set(turkiye).intersection(result):
                    result[lead]='双震序列 · 灾区关联';result[second]='双震序列 · 灾区关联'
            elif late and not early and not re.search('sequence|trigger|序列|触发',title,re.I):
                for n in turkiye:result.pop(n,None)
            evidence={i:k for i,k in evidence.items() if i in result}
        if len(result)>7:return {}
        # Drop weak regional matches if a more specific case already explains a single event.
        if len(result)>1 and len(ty)<=1 and not re.search('sequence|earthquakes|doublet|twin|series|双震|序列|多次',title,re.I):
            strong=[i for i,k in evidence.items() if self.byname[k][i]=='specific']
            if strong:
                for i in list(result):
                    if i not in strong and i in evidence and self.byname[evidence[i]][i]=='region':
                        result.pop(i)
        # Preserve the main subject when a study also names an earlier earthquake.
        def relevance(i):
            key=evidence.get(i,'')
            first=ts.find(key) if key else -1
            score=priority.get(i,0)+(2 if first>=0 and first<80 else 0)
            return (-score, first if first>=0 else len(ts), i)
        return {i:result[i]for i in sorted(result,key=relevance)}
