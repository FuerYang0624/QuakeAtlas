"""Conservative assignment of scientific works to independently registered earthquakes."""
from __future__ import annotations
from metadata import *
from catalogue import cases, REGIONS
from collections import defaultdict
from functools import lru_cache
from pypinyin import lazy_pinyin

TOPICS=read(CONFIG/'topics.json')
RULES={k:re.compile(regex,re.I) for k,zh,en,regex in TOPICS}
def topics(title,body=''):
    main=[k for k,r in RULES.items()if r.search(title)]
    extra=[k for k,r in RULES.items()if k not in main and r.search(body)]
    if main and main[0]=='impact':extra=[k for k in extra if k in ('ground','impact','landslide','tsunami','synthesis')]
    return (main+extra)[:6] or ['other']

FOCUS=re.compile(r'earth[- ]?quake|(?:mega)?quake|fault(?:ing)?\b|tremor|seism|foreshocks?|aftershocks?|tsunami|rupture|ground motion|shaking|co[- ]?seismic|afterslip|geodetic|震|海啸|海嘯|断层|断裂|同震|破裂|津波|terremoto|sismo|deprem|gempa bumi|séisme',re.I)
EXCLUDE=re.compile(r'\b(?:earthquake metaphor|political earthquake|electoral earthquake|economic earthquake|solar tsunami|tsunami of|tsunami in the sun|twitter tsunami|financial tsunami|silent tsunami|tsunami waves? in (?:the )?(?:solar|corona)|football earthquake|moonquake)\b',re.I)
IMPACT=re.compile(r'\b(?:victims?|recovery|impact|response|subsidence|evacuation|disaster|displacement|hazards?|damage|survey|liquefaction|landslides?|deformation|slip|faults?)\b|滑坡|形变|变形|位移|断层|液化',re.I)
BROAD={fold(i)for i in 'China|Taiwan|Haiti|Russia|Tibet|Turkey|Turkey earthquake|Türkiye|Venezuela|Venezuelan|Iran|Mexico|Cuba|Chile|Sikkim|Nepal|Colombia|Albania|Morocco|Afghanistan|Costa Rica|Croatia|New Zealand|Ecuador|Myanmar|Burma|Tonga|Fiji|Gansu|Tajikistan|Shumagin|Indian Ocean|Guerrero|Alaska|Japan Trench|Kermadec|East Anatolian|central Italy|Luzon|Japan|Panama|Sabah|Hawaii|Mindanao|Hokkaido|Papua New Guinea|Solomon Islands|Tibet earthquake|Tibetan earthquake|Indonesia|Sumatra|Vanuatu|Puerto Rico|Sanriku|Pakistan|Kamchatka|Fukushima|日本|缅甸|尼泊尔|海地|智利|斐济|摩洛哥|新西兰|土耳其|菲律宾|台湾|东印度洋|委内瑞拉|哥伦比亚|爱琴海|阿富汗|印尼|印度|厄瓜多尔|千岛群岛|北海道|马来西亚|福岛|苏门答腊|巴拿马|汤加'.split('|')}
EXACT_HIST={'tangshan':1976,'唐山':1976,'汶川':2008,'wenchuan':2008,'hualien':2018,'花莲':2018,'fukushima':2011,'福岛':2011}
DOUBLETS={'wharton','venezuela','turkiye'}
NUMBER=r'([4-9]\s*[.．]\s*\d)'
MAG=re.compile(r'(?:(?<![a-z])m(?:agnitude|[wsbl]w?|ww)?[\s=~:≈_-]*|震级\s*)'+NUMBER+r'|'+NUMBER+r'\s*级',re.I)
YEAR=re.compile(r'(?<!\d)(?:19\d\d|20[0-3]\d)(?!\d)')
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
    utc=asdate(e['t'])
    times=[utc,utc.astimezone(BJ)if e['cn']else utc+timedelta(hours=round(e['lon']/15))]
    return sorted(set(t.date().isoformat() for t in times))
def dayMatch(text,days):
    for day in days:
        y,m,d=map(int,day.split('-'));mo=datetime(y,m,d).strftime('%b').lower()
        if re.search(rf'(?<!\d)(?:0?{d}(?:th|rd|st|nd)?\s+{mo}[a-z]*|{mo}[a-z]*\s+0?{d}(?!\d)|0?{m}月\s*0?{d}日|{y}[./-]0?{m}[./-]0?{d}(?!\d))',text,re.I):
            return True
    return False
def matchesmag(e,mags):
    return any(abs(a['m']-m)<=.205 for a in e['solutions'].values()for m in mags)
def mags(s):return {float(re.sub(r'\s','',a or b))for a,b in MAG.findall(s)}
def near_year(s,key,year):
    return any(str(year) in s[max(0,m.start()-66):m.end()+66] for m in re.finditer(re.escape(key),s))
class Index:
    def __init__(self,events):
        self.e={e['id']:e for e in events}
        self.c={c['id']:c for c in cases()}
        self.byname=defaultdict(dict);self.series=defaultdict(list)
        self.days={};self.unique=set();self.special={}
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
            for a in aliases(e):self.byname[a].setdefault(i,'auto')
        import ahocorasick
        self.trie=ahocorasick.Automaton()
        for a,v in self.byname.items():
            if a and len(a)>=2:self.trie.add_word(a,a)
        self.trie.make_automaton()
    def candidates(self,s):
        for j,w in self.trie.iter(s):
            if w[0].isascii() and (j-len(w)>=0 and s[j-len(w)].isalpha() and s[j-len(w)].isascii() or j+1<len(s) and s[j+1].isalpha()and s[j+1].isascii()):continue
            yield w
    def assign(self,p):
        title=p['title'];ab=p.get('_abstract','')[:2500]
        if EXCLUDE.search(title) or not FOCUS.search(title+' '+ab[:850]):return {}
        if not (FOCUS.search(title)or IMPACT.search(title)or FOCUS.search(ab[:320])):return {}
        ts=fold(title);body=fold(ab[:1100])
        names=set(self.candidates(ts));ba=set(self.candidates(body))
        if not(names or ba):return {}
        ty=set(map(int,YEAR.findall(title)));tm=mags(title)
        year=int(p['date'][:4])
        result={};evidence={};priority={}
        for key in sorted(names|ba,key=lambda a:(-len(a),a)):
            in_t=key in names
            parts=ts if in_t else body
            matches=[]
            for i,level in self.byname[key].items():
                event=self.e[i];days=self.days[i];y=int(days[0][:4])
                if year<y or p['date']<days[0][:len(p['date'])]:continue
                if ty and y not in ty and (in_t or not names):continue
                if not in_t and names and any(k in self.byname and any(t!='auto'for t in self.byname[k].values())for k in names):continue
                yr=(y in ty if in_t else False)or near_year(body,key,y)or (in_t and str(y) in body[:240])
                if ty and len(ty)>1 and in_t and not near_year(ts,key,y):continue
                if not in_t and not near_year(parts,key,y):continue
                if level=='auto' and not yr:continue
                if not yr and (level=='broad' or year>y+6 or not in_t or key in EXACT_HIST):continue
                if not yr and YEAR.search(ab[:380]):continue
                if not in_t and FOCUS.search(ab[:700]) is None:continue
                if level=='broad' and not in_t and (parts.find(key)>300 or not FOCUS.search(title)):continue
                if level=='broad' and in_t and not ty and key not in ba and not tm:continue
                if level=='specific' and not yr and not FOCUS.search(title)and not tm:continue
                day=dayMatch(title,days) or dayMatch(ab[:340],days)
                mag=matchesmag(event,tm)
                if tm and not mag and not day and not (level=='specific' and yr and any(abs(event['m']-m)<.46 for m in tm)):continue
                if level=='auto' and not (mag or day):continue
                if level=='broad' and not (day or mag or (in_t and y in ty and FOCUS.search(title))):continue
                if level=='specific' and (key in ('fukushima','福岛','japan trench','sanriku','sagaing','east anatolian','石川','bogo','ciudad')) and not yr:continue
                if not yr and len({self.e[z]['t'][:4]for z in self.byname[key]if z in self.special and self.byname[key][z]=='specific' and int(self.e[z]['t'][:4])<=year})>1 and not (mag or day):continue
                if not yr and not mag and not day and (len(key)<=2 and not re.search(re.escape(key)+'.{0,14}(?:震|断裂)',title)):continue
                score=(5 if in_t else 2)+(3 if level=='specific' else 1 if level=='broad' else 0)+3*yr+4*day+3*mag
                matches.append((score,i,('标题' if in_t else '摘要')+'地名'+(' · 年份' if yr else '')+(' · 震级' if mag else '')+(' · 日期' if day else '')))
            if not matches:continue
            matches.sort(reverse=True)
            value,i,how=matches[0]
            if len(matches)>1 and matches[1][0]==value:continue
            if value>priority.get(i,0):
                priority[i]=value;result[i]=how;evidence[i]=key
        if not result:return {}
        # A broad doublet reference without a single focal magnitude indexes both events.
        for i in list(result):
            series=self.special.get(i,{}).get('series')
            if series in DOUBLETS and len(self.series[series])>1:
                evs=self.series[series]
                group=bool(re.search(r'doublet|twin |sequence|earthquakes|双震|地震序列|([两双]次)',title,re.I))
                broad=evidence[i] in BROAD or evidence[i] in ('kahramanmaras','turkey syria','turkiye syria','土叙','卡赫拉曼马拉什','wharton basin')
                if (group and (broad or len(tm)>1))or (broad and not tm and i==min(evs)):
                    for other in evs:
                        if other not in result:result[other]='双震序列 · 共同研究'
        if len(result)>7:return {}
        return dict(sorted(result.items()))
