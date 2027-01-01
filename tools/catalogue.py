"""Preserve an append-only event number; solutions from agencies remain distinguishable."""
from __future__ import annotations
from fetch import *
import collections, math, re
from itertools import chain
from functools import lru_cache

REGIONS='北京 天津 上海 重庆 河北 山西 辽宁 吉林 黑龙江 江苏 浙江 安徽 福建 江西 山东 河南 湖北 湖南 广东 海南 四川 贵州 云南 陕西 甘肃 青海 台湾 内蒙古 广西 西藏 宁夏 新疆 香港 澳门 中国台湾'.split()
CHINA=re.compile(r'(?:, China$|, Taiwan$|\bTaiwan\b|Xizang|Tibetan Plateau|Xinjiang|Qinghai|Sichuan|Xizang|Yunnan, China)',re.I)
def jsonlines(fn):
    if not fn.exists():return
    with fn.open(encoding='utf-8') as f:
        for line in f:
            if line.strip():yield json.loads(line)
def save(fn,rows):write(fn,'\n'.join(map(pack,rows)))
def clean(s):return ' '.join((s or '').split())[:135]

@lru_cache(160000)
def seconds(t):return int(asdate(t).timestamp())

def distance(x,y):
    a,b=map(math.radians,(x['lat'],y['lat']))
    dlon=math.radians(x['lon']-y['lon'])
    h=math.sin((a-b)/2)**2+math.cos(a)*math.cos(b)*math.sin(dlon/2)**2
    return 12742*math.asin(min(1,math.sqrt(h)))

PRODUCTS=('finite-fault','moment-tensor','shakemap')
def products(row):
    types=set((row.get('properties',{}).get('types')or'').split(','))
    return [p for p in PRODUCTS if p in types]
def solution(src,row):
    if src=='usgs':
        p=row['properties']
        if p.get('type')!='earthquake':return
        lon,lat,depth=row['geometry']['coordinates'][:3]
        place=clean(p['place'])
        t=datetime.fromtimestamp(p['time']/1000,UTC)
        key,mag,typ=row['id'],p['mag'],p.get('magType') or 'M'
    elif src=='emsc':
        p=row['properties']
        if p.get('evtype','ke') not in ('ke','se','earthquake'):return
        lat,lon,depth=p['lat'],p['lon'],p.get('depth')
        place=clean(p.get('flynn_region')).title().replace('P.N.G.','PNG')
        t=asdate(p['time'])
        key,mag,typ=p['unid'],p['mag'],p.get('magtype') or 'M'
    else:
        lat,lon,depth=row['latitude'],row['longitude'],row['depth']
        t=datetime.strptime(row['time'],'%Y-%m-%d %H:%M:%S').replace(tzinfo=BJ)
        key,mag,typ=row['id'],row['magnitude'],'M'
        place=clean(row.get('location'))
    if not mag or not 1<float(mag)<=10 or not -90<=float(lat)<=90 or not -180<=float(lon)<=180 or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,80}',str(key)):return
    if t<datetime(2000,1,1,tzinfo=UTC) or t>now()+timedelta(minutes=10):return
    info=dict(id=str(key),t=iso(t),lat=round(float(lat),4),lon=round(float(lon),4),z=round(float(depth),2) if depth is not None else None,
              m=round(float(mag),2),type=typ[:8],place=place)
    if src=='usgs':
        if p.get('sig',0)>=600:info['sig']=int(p['sig'])
        if items:=products(row):info['products']=items
    if src=='cenc' and (row.get('domestic') or place.startswith(tuple(REGIONS))):info['cn']=True
    return info

def domestic(s):
    if 'cenc' in s:return bool(s['cenc'].get('cn'))
    primary=s.get('usgs') or s.get('emsc') or s.get('noaa')
    if not (18<=primary['lat']<=54 and 73<=primary['lon']<=135):return False
    place=primary['place']
    return bool(CHINA.search(place) and not re.search('border|, (?:Nepal|India|Pakistan|Myanmar)$',place,re.I))

def present(solutions):
    cn=domestic(solutions)
    preferred=('cenc','usgs','emsc','noaa') if cn else ('usgs','emsc','cenc','noaa')
    src=next(k for k in preferred if k in solutions)
    a=solutions[src]
    return dict(src=src,t=a['t'],lat=a['lat'],lon=a['lon'],m=a['m'],z=a['z'],type=a['type'],cn=cn)

def qualifies(s):
    peak=max(x['m'] for x in s.values())
    return peak>=6.5 or (domestic(s) and (peak>=5 or s.get('cenc',{}).get('m',0)>=4.5)) or ('sig' in s.get('usgs',{}) and peak>=5.5)

def publishable(e):
    # A legacy tsunami, significance flag or an old domestic bulletin is
    # not by itself a paper about a small earthquake. A manually tracked or
    # literature-confirmed case already has an immutable identifier.
    if e.get('id'):return True
    if e['t']<'2010':return max(v['m'] for v in e['solutions'].values())>=6.5
    return bool(e.get('key') or e.get('ncei') or e.get('wave') or qualifies(e['solutions']))

def magnitude(v):
    m=v.get('type','M').lower()
    return ('Mw' if m.startswith('mw') else {'mb':'mb','ms':'Ms','ml':'ML','m':'M','md':'Md'}.get(m,'M'))+f" {v['m']:.1f}"

class Pool:
    def __init__(self,previous=()):
        self.alias=read(CONFIG/'agency_links.json',{})
        self.ids={};self.times=collections.defaultdict(list);self.events=[]
        for e in previous:
            self.events.append(e)
            for k,v in e['solutions'].items():self.remember(k,v,e)
    def remember(self,k,v,e):
        self.ids[(k,v['id'])]=e
        self.times[seconds(v['t'])//30].append(e)
    def closest(self,v,src=None,dt=24,km=100,dm=1.2):
        ts=seconds(v['t']);best=None;rank=float('inf')
        seen=set()
        for i in range((ts-dt)//30,(ts+dt)//30+1):
            for e in self.times.get(i,()):
                if id(e) in seen:continue
                seen.add(id(e))
                vs=e['solutions']
                if src and src in vs and src!='cenc':continue
                for old in vs.values():
                    delta=abs(seconds(old['t'])-ts)
                    if delta>dt:continue
                    if abs(v['m']-old['m'])>dm and (delta>2 or distance(old,v)>14):continue
                    d=distance(old,v)
                    if d>km and not (src and v['m']>=7.4 and delta<=10 and d<=170 and abs(v['m']-old['m'])<.22):continue
                    score=delta+d*.32+abs(v['m']-old['m'])*4
                    if score<rank:rank=score;best=e
        return best
    def add(self,src,rows):
        for row in rows:
            try:v=solution(src,row)
            except (ValueError,KeyError,TypeError,OverflowError):continue
            if not v:continue
            e=self.ids.get((src,v['id'])) or self.ids.get(('usgs',self.alias.get(v['id'])))
            if e is None:
                e=self.closest(v,src,dt=19,km=100 if v['m']>=6.4 else 65)
            if e is None and src=='emsc':
                dupe=self.closest(v,dt=2,km=11,dm=.25)
                if dupe and src in dupe['solutions']:continue
            if e is None:
                e={'solutions':{}};self.events.append(e)
            before=e['solutions'].get(src)
            if src=='cenc' and before and before['id'].startswith('CC.') and v['id'].startswith('NE.'):continue
            if src=='usgs' and before and before.get('products') and 'types'not in row.get('properties',{}):
                v['products']=before['products']
            if before==v:continue
            e['solutions'][src]=v
            self.remember(src,v,e)
    def supplement(self,kind,rows):
        for r in rows:
            try:
                date=datetime(*[int(r.get(k) or 0)for k in ['year','month','day','hour','minute','second']],tzinfo=UTC)
                if (kind=='waves' and r.get('earthquakeEventId') and r.get('publish') is True and
                    r.get('eventValidity')in (3,4) and r.get('causeCode')in (1,2,3)):
                    # NOAA sometimes locates a landslide rather than the inland
                    # mainshock, or omits the origin time. Require the explicit
                    # NCEI cross-reference, same UTC day and consistent magnitude.
                    candidates=[e for e in self.events if e.get('ncei')==r['earthquakeEventId']]
                    if candidates:
                        if len(candidates)!=1:continue
                        e=candidates[0];v=present(e['solutions'])
                        mw=r.get('eqMagMw') or r.get('eqMagnitude')
                        if v['t'][:10]!=date.date().isoformat() or (mw is not None and abs(v['m']-float(mw))>.65):continue
                        if e.get('wave',{}).get('id',r['id'])==r['id']:
                            e['wave']=dict(id=int(r['id']),valid=int(r['eventValidity']))
                        continue
                if 'hour' not in r or 'minute' not in r:continue
                mag=r.get('eqMagnitude') or r.get('magnitude') or r.get('mag')
                v=dict(t=iso(date),lat=float(r['latitude']),lon=float(r['longitude']),m=float(mag))
                ref='ncei-'+str(int(r['id']))
                e=self.ids.get(('usgs',self.alias.get(ref))) if kind=='significant' else None
                e=e or self.closest(v,dt=75,km=110,dm=.65)
                if kind=='significant' and not e and date>=datetime(2000,1,1,tzinfo=UTC) and date<=now():
                    ref='ncei-'+str(int(r['id']))
                    v.update(id=ref,place=clean(r.get('locationName','')).title(),type='Mw' if r.get('eqMagMw')==mag else 'M',z=r.get('eqDepth'))
                    if 'second' not in r:v['minute']=True
                    e={'solutions':{'noaa':v}}
                    self.events.append(e);self.remember('noaa',v,e)
                if not e:continue
                if kind=='waves':
                    if int(r.get('eventValidity',0))<3 or r.get('causeCode') not in (1,2,3):continue
                    e['wave']=dict(id=int(r['id']),valid=int(r['eventValidity']))
                else:e['ncei']=int(r['id'])
            except (ValueError,TypeError,KeyError,OverflowError):continue

    def finish(self,customs):
        for e in self.events:e.update(present(e['solutions']))
        ids={c['id']:c for c in customs}
        matched=set()
        for e in self.events:
            for s in e['solutions'].values():
                if s['id'] in ids:e['key']=s['id'];matched.add(s['id']);break
        valid=[e for e in self.events if publishable(e)]
        current=max([e.get('id',0) for e in valid],default=0)
        for e in sorted(valid,key=lambda a:(a['t'],a['lon'])):
            if not e.get('id'):
                current+=1;e['id']=current
        lost=set(ids)-matched
        if lost:print('Not matched:',', '.join(sorted(lost))[:350])
        return sorted(valid,key=lambda a:a['id'])

def cases():
    rows=[]
    path=CONFIG/'cases.tsv'
    if not path.exists():return rows
    for l in path.read_text().strip().splitlines():
        if not l.strip() or l.startswith('#'):continue
        fields=l.strip().split('\t')
        k,zh,en,aliases=fields[:4]
        rec=dict(id=k,zh=zh,en=en,aliases=[a.strip() for a in aliases.split('|')if a.strip()])
        if len(fields)>4:rec['series']=fields[4]
        rows.append(rec)
    if len({r['id']for r in rows})!=len(rows):raise ValueError('duplicate case ID')
    return rows

def snapshot(src):
    a=Pool()
    for k in ('usgs','emsc','cenc'):
        for f in sorted(src.glob(k+'-*.json'),reverse=True):a.add(k,read(f))
        if k=='cenc':
            for f in sorted((src.parent/'bulletins').glob('*.json')):a.add(k,read(f)[0])
    for k in ('significant','waves'):a.supplement(k,read(src/f'noaa-{k}.json',[]))
    return a
if __name__=='__main__':
    base=Path(sys.argv[1]) if len(sys.argv)>1 else CACHE/'raw'
    a=snapshot(base)
    records=a.finish(cases())
    print('Solutions grouped',len(a.events),'included',len(records),'domestic',sum(e['cn'] for e in records))
    save(CACHE/'draft.jsonl',records)
    if '--initialize' in sys.argv:
        target=DATA/'events.jsonl'
        if target.exists() or len(records)<1000:sys.exit('Refusing to replace registered IDs or use a partial snapshot.')
        save(target,records)
