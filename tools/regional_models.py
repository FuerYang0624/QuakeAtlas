"""National source models. Keep provenance distinct from observed displacement."""
from __future__ import annotations

import csv
import io
import math
import re
import time
import tomllib
import xml.etree.ElementTree as ET
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from catalogue import seconds, distance
from fetch import DATA, asdate, get, iso, read, write, RateLimited

ROOT = DATA / 'observations'
NIED = 'https://www.kyoshin.bosai.go.jp'
JAPAN = NIED + '/ja/inversion/'
JST = timezone(timedelta(hours=9))
# Keep the paths relative. Neither downloaded HTML nor a URL from a search
# result can set the destination host for a reader or a future request.
JP_PATH = re.compile(r'([a-zA-Z0-9_-]{2,55}_((?:(?:19|20)\d{6}|0\d{5})))/inversion(_rp)?/')
NAME = re.compile(r'src_nied_[a-zA-Z0-9_.-]{5,96}\.txt')
NZ = 'https://github.com/GeoNet/data'
TREE = 'https://api.github.com/repos/GeoNet/data/git/trees/main?recursive=1'
RAW = 'https://raw.githubusercontent.com/GeoNet/data/'
QUERY = 'https://service.geonet.org.nz/fdsnws/event/1/query'
NZ_PATH = re.compile(r'rupture-models/(20[0-9]\d[01]\d[0-3]\d)-[a-zA-Z0-9-]+/[A-Za-z0-9_-]+/(?:[A-Za-z0-9_-]+/)?')
NZ_NAME = re.compile(r'[A-Za-z0-9_-]+\.(?:csv|fsp|mat|png)|model\.meta')
NZ_ID = re.compile(r'(?:\d{6,9}|20\d\dp\d{6})')
SHA = re.compile('[0-9a-f]{40}')
NZ_ZONE = ZoneInfo('Pacific/Auckland')


def jp_day(code):
    # The 2008 Iwate–Miyagi page uses YYMMDD in its actual path.
    return '20'+code if len(code)==6 else code

def japan(html):
    doc = BeautifulSoup(html,'html.parser')
    matches = [table for table in doc.select('table') if
               {'日時','マグニチュード','デジタルデータ'} <= {x.get_text(strip=True) for x in table.select('th')}]
    if len(matches) != 1:
        raise ValueError('Missing NIED source model table')
    entries = {}
    for anchor in matches[0].select('a[href^="/ja/inversion/"]'):
        path = anchor['href'][len('/ja/inversion/'):]
        fields = JP_PATH.fullmatch(path)
        if not fields or jp_day(fields[2]) < '20000101':
            continue
        tr = anchor.find_parent('tr')
        cells = tr.select('td') if tr else []
        if len(cells) == 5:
            date = cells[0].get_text(strip=True)
            origin = datetime.strptime(date,'%Y/%m/%d %H:%M').replace(tzinfo=JST)
            m = float(cells[2].get_text(strip=True))
            if origin.strftime('%Y%m%d') != jp_day(fields[2]) or not 4 <= m <= 10:
                raise ValueError('NIED date or magnitude mismatch')
            row = dict(t=iso(origin),m=m)
        elif fields[3] and fields[1] + '/inversion/' in entries:
            # The second Kumamoto geometry spans the same date and magnitude
            # cells even if an HTML parser closes the table row early.
            base = entries[fields[1] + '/inversion/']
            row = dict(t=base['t'],m=base['m'])
        else:
            raise ValueError('Missing date on NIED summary')
        previous = anchor.find_parent('td').find_previous_sibling('td')
        files = previous.select('a[name="degital_data"][data-name]') if previous else []
        if files:
            name = files[0]['data-name']
            if (len(files)!=1 or not NAME.fullmatch(name) or
                    not name.startswith(('src_nied_'+jp_day(fields[2]), 'src_nied_'+jp_day(fields[2])[2:]))):
                raise ValueError('NIED download mismatch')
            row['file'] = name
        if path in entries:
            raise ValueError('Repeated NIED model')
        entries[path] = dict(path=path,**row)
    if not entries:
        raise ValueError('Empty NIED archive')
    return sorted(entries.values(),key=lambda x:x['path'])


def load_japan(probe, result):
    rows = japan(get(JAPAN,text=True,timeout=22,size=2_000_000,attempts=2))
    old = read(ROOT/'nied.json',[])
    known = {r['path']:r for r in rows}
    if any(r['path'] not in known or (r.get('file') and not known[r['path']].get('file')) for r in old):
        raise ValueError('Incomplete NIED archive')
    result['nied'] = rows
    probe.accept([],len(rows))


def directories(tree):
    if tree.get('truncated') is not False or not SHA.fullmatch(tree['sha']):
        raise ValueError('Incomplete GeoNet file tree')
    bundles = defaultdict(dict)
    for obj in tree['tree']:
        if obj.get('type')!='blob' or not obj['path'].startswith('rupture-models/'):
            continue
        folder,_,name = obj['path'].rpartition('/')
        if not NZ_PATH.fullmatch(folder+'/') or not NZ_NAME.fullmatch(name):
            continue
        if obj.get('mode')!='100644' or not SHA.fullmatch(obj['sha']) or not 0 < obj['size'] <= 16_000_000:
            raise ValueError('Unexpected GeoNet object')
        k = name.rsplit('.',1)[1]
        files = bundles[folder+'/']
        if k in files:
            raise ValueError('Multiple GeoNet model files of the same type')
        files[k] = [name,obj['sha']]
    if not bundles or any(not {'meta','csv','fsp'} <= set(fs) for fs in bundles.values()):
        raise ValueError('Missing GeoNet model files')
    return dict(bundles)


def event_xml(xml,key):
    if not NZ_ID.fullmatch(key) or not xml or re.search(r'<!DOCTYPE|<!ENTITY',xml,re.I):
        raise ValueError('Unexpected GeoNet QuakeML')
    events = ET.fromstring(xml).findall('.//{*}event')
    if len(events)!=1 or events[0].get('publicID')!='smi:nz.org.geonet/'+key:
        raise ValueError('Wrong GeoNet event')
    event = events[0]
    def preferred(kind):
        wanted = event.findtext('{*}preferred'+kind.capitalize()+'ID')
        nodes = [n for n in event.findall('{*}'+kind) if wanted and n.get('publicID')==wanted]
        if len(nodes)!=1:
            raise ValueError('No preferred solution')
        return nodes[0]
    o = preferred('origin')
    stamp = o.findtext('{*}time/{*}value')
    if not stamp.endswith(('Z','+00:00')):
        raise ValueError('Missing UTC offset')
    loc = dict(id=key,t=iso(asdate(stamp)),lat=float(o.findtext('{*}latitude/{*}value')),
               lon=float(o.findtext('{*}longitude/{*}value')),m=round(float(preferred('magnitude').findtext('{*}mag/{*}value')),3))
    if not -90 <= loc['lat'] <= 90 or not -180 <= loc['lon'] <= 180 or not 0 < loc['m'] < 10:
        raise ValueError('Invalid GeoNet origin')
    return loc


def patches(text, fsp, key):
    # The reported depth column has anomalous scale for two Cook Strait
    # models. No rescaling or inferred slip unit is applied.
    tag = re.search(r'(?im)^%\s*EventTAG:\s*(\S+)',fsp)
    if not tag or tag[1] != key:
        raise ValueError('FSP and event ID differ')
    rows = csv.reader(io.StringIO(text))
    head = [v.strip().lower() for v in next(rows)]
    if len(head)!=11 or [v.split(' ')[0] for v in head[:5]]!=['segment','lon','lat','depth','slip']:
        raise ValueError('Unknown GeoNet slip table')
    count = 0
    peak = 0
    suspect = head[3]!='depth (m)' or head[4]!='slip (m)'
    segments = set()
    for row in rows:
        if not row:continue
        if len(row)!=len(head):raise ValueError('Incomplete GeoNet patch')
        depth,slip = float(row[3]),float(row[4])
        if not math.isfinite(depth) or not 0 <= slip < 200:
            raise ValueError('Bad GeoNet slip value')
        if depth < -5000 or depth > 800000:suspect=True
        count += 1
        peak = max(peak,slip)
        segment = float(row[0])
        if not segment.is_integer() or not 0<=segment<10000:raise ValueError('Not a segment ID')
        segments.add(int(segment))
    if not count or peak<=0:
        raise ValueError('Missing slip model')
    info = dict(patches=count,segments=len(segments))
    if not suspect:
        info['peak'] = round(peak,4)
    else:
        info['unitsPending'] = True
    return info


def nz_model(folder, files, revision, source, origin):
    mark = NZ_PATH.fullmatch(folder)
    if not mark or not SHA.fullmatch(revision):
        raise ValueError('Unexpected path to GeoNet model')
    meta = tomllib.loads(source(files['meta']))
    title = meta['model']['citation'].strip('[] ')
    info = meta['source']
    loc = dict(lat=info['evlat'],lon=info['evlon'])
    ids = [k.strip() for k in meta['event']['public_ids'].split(',')]
    day,month,year = meta['event']['evdate']
    if (not 1<=len(ids)<=8 or not all(NZ_ID.fullmatch(k) for k in ids) or len(set(ids))!=len(ids)
            or f'{year:04d}{month:02d}{day:02d}'!=mark[1] or not 0<info['Mw']<10
            or not -90<=loc['lat']<=90 or not -180<=loc['lon']<=180 or not 3<=len(title)<=100):
        raise ValueError('Invalid GeoNet model metadata')
    origins = [origin(k) for k in ids]
    if any((x['id']!=k or distance(x,loc)>90 or abs(x['m']-info['Mw'])>1.
            or asdate(x['t']).astimezone(NZ_ZONE).strftime('%Y%m%d')!=mark[1]) for x,k in zip(origins,ids)):
        raise ValueError('Mismatch between GeoNet model and catalogue')
    cols = patches(source(files['csv']),source(files['fsp']),ids[0])
    return dict(folder=folder,files=files,rev=revision,title=title,
                origins=origins,mw=info['Mw'],**cols)


def load_nz(probe,result,deep=False):
    old = {v['folder']:v for v in read(ROOT/'nz-slip.json',[])}
    if old and not deep and probe.previous.get('success'):
        probe.deferred=True
        return
    tree = get(TREE,timeout=35,size=9_000_000,attempts=2)
    bundles = directories(tree)
    if old.keys()-bundles.keys():
        raise ValueError('Missing GeoNet directories')
    queue = [d for d,files in bundles.items() if not d in old or old[d]['files'] != files]
    for folder in queue[:3]:
        def source(file):
            time.sleep(2)
            path = RAW + tree['sha'] + '/' + folder + file[0]
            return get(path,text=True,attempts=1,timeout=20,size=3_000_000)
        def origin(key):
            time.sleep(2)
            return event_xml(get(QUERY,dict(eventid=key),text=True,timeout=20,attempts=1,size=4_000_000),key)
        try:
            old[folder] = nz_model(folder,bundles[folder],tree['sha'],source,origin)
        except RateLimited as error:
            probe.issue(error)
            break
        except Exception as error:
            probe.issue(error)
    if len(queue)>3:probe.issue('additional model files pending')
    if old:result['nz-slip'] = [old[d] for d in sorted(old)]
    probe.accept([],len(bundles))


def commit(result):
    for key in ('nied','nz-slip'):
        if key in result:write(ROOT/(key+'.json'),result[key])


def matches_japan(entry,event):
    # Bulletin precision is one minute JST. Origin estimates sometimes
    # round across the minute. Reject ambiguous pairs rather than guessing.
    dt = seconds(event['t']) - seconds(entry['t'])
    return (-13<=dt<=70 and 23<=event['lat']<=47 and 121<=event['lon']<=155
            and abs(event['m']-entry['m'])<=.55)


def matches_nz(entry,event):
    return (abs(seconds(event['t'])-seconds(entry['t']))<=14
            and abs(event['m']-entry['m'])<=.65 and distance(entry,event)<=55)


def unique(events,record,fits):
    eligible = [e['id'] for e in events if fits(record,e)]
    return eligible[0] if len(eligible)==1 else None


def generate(events, by):
    jp = read(ROOT/'nied.json')
    nz = read(ROOT/'nz-slip.json')
    summary = {}
    used = set()
    for v in jp:
        stamp = JP_PATH.fullmatch(v['path'])
        if (not stamp or jp_day(stamp[2])!=asdate(v['t']).astimezone(JST).strftime('%Y%m%d')
                or ('file'in v and not NAME.fullmatch(v['file'])) or v['path'] in used):
            raise ValueError('NIED receipt changed')
        used.add(v['path'])
        i = unique(events,v,matches_japan)
        if i:by.setdefault(i,{}).setdefault('nied',[]).append(v)
    used = set()
    for v in nz:
        folder = v['folder']
        if (not NZ_PATH.fullmatch(folder) or not SHA.fullmatch(v['rev']) or folder in used
                or not {'meta','csv','fsp'}<=v['files'].keys() or not v['origins']
                or not all(NZ_NAME.fullmatch(n) and n.endswith('.'+kind) and SHA.fullmatch(sha)
                           for kind,(n,sha) in v['files'].items())):
            raise ValueError('GeoNet receipt changed')
        used.add(folder)
        for o in v['origins']:
            if not NZ_ID.fullmatch(o['id']):raise ValueError('Bad GeoNet ID')
            i = unique(events,o,matches_nz)
            if i:
                by.setdefault(i,{}).setdefault('nzSlip',[]).append(dict(v,linked=o['id']))
    for key,records,field in [('nied',jp,'path'),('nzSlip',nz,'folder')]:
        hits = [v for r in by.values() for v in r.get(key,[])]
        summary[key] = dict(indexed=len(records), matched=len({v[field] for v in hits}),
                            events=sum(key in r for r in by.values()))
    return summary
