"""Reproduce a small attributed derivative of Vera, Tilmann & Saul's BP data.

Zenodo record 10495468, CC BY 4.0, https://doi.org/10.5281/zenodo.10495468.
Run manually with --import-data. A normal build uses the checked-in derivative.
"""
from __future__ import annotations
import argparse
import csv
import hashlib
import math
import re
import zipfile
from datetime import datetime
from io import BytesIO
from pathlib import Path
from catalogue import distance,jsonlines,save
from fetch import CACHE,CONFIG,DATA,UA,UTC,asdate,req

ARTICLE='10.1029/2023jb027260'
DATASET='10.5281/zenodo.10495468'
FILE=CONFIG/'vera2024.jsonl'
SUMS={
    'Supporting_Data_Set_S1.zip':'2cd4158da4b3a198832dc99b4fd7560450ba696b20962d35fcf41f80ab0ef6c2',
    'Supporting_Data_Set_S2.csv':'583867f39aced2e5331c9f87b7ebd551722a1228d318c83b40e2bdd39cd1da45',
    'Supporting_Data_Set_S3.csv':'56d2eb2654ee2c3696e35edb3cdf401d5dc76ade7d2d6c078a6c14f65e9c8e00'
}
# Exceptions in the deposit, kept visible on the respective event pages.
# Map sample number to the checked S1 directory time, not a new origin time.
EXCEPTIONS={11:'201311170924',49:'201902221017',52:'202209102346'}

def source(name,folder):
    path=folder/name
    if not path.exists():
        endpoint='https://zenodo.org/api/records/10495468/files/'+name+'/content'
        with req.urlopen(req.Request(endpoint,headers={'User-Agent':UA}),timeout=50) as res:
            contents=res.read(5_000_000)
    else:contents=path.read_bytes()
    if hashlib.sha256(contents).hexdigest()!=SUMS[name]:
        raise ValueError('Different version of '+name)
    if not path.exists():
        folder.mkdir(parents=True,exist_ok=True)
        path.write_bytes(contents)
    return contents

def directory(number,stamp):
    return EXCEPTIONS.get(number,re.sub('[^0-9]','',stamp[:16]))

def identity(row,events):
    # S2 #49 has a malformed time, so check the minute of the named S1 files
    # plus epicentre and magnitude. S2 #11 and #52 give valid UTC times.
    n=int(row[1])
    base=row[3][:19] if n!=49 else '2019-02-22T10:17:00'
    dt=datetime.fromisoformat(base).replace(tzinfo=UTC)
    loc={'lon':float(row[4]),'lat':float(row[5])}
    hits=[]
    for e in events:
        us=e.get('solutions',{}).get('usgs')
        if not us or e.get('retired') or abs((asdate(us['t'])-dt).total_seconds())>(60 if n==49 else 25):continue
        # Sample 45 spans a sequence. Its 300-s window starts with the first
        # event. Retain that single window instead of assigning two copies.
        sequence=n==45 and us['id']=='us6000f4ly' and float(row[2])==8.3
        if distance(us,loc)<=75 and (sequence or abs(float(row[2])-us['m'])<=.35):hits.append(us['id'])
    if len(hits)!=1:raise ValueError(('Non-unique catalogue match',row[:4],hits))
    return hits[0]

def samples(archive,path,digits):
    content=archive.read(path).decode().splitlines()
    rows=[]
    for line in content:
        if line.startswith('#') or not line.strip():continue
        values=list(map(float,line.split()))
        if len(values)!=len(digits) or not all(map(math.isfinite,values)):
            raise ValueError('Unexpected sample shape')
        if values[-2]!=int(values[-2]) or not 0<=values[-1]<=1:raise ValueError('Invalid scale')
        rows.append([round(v,p) if p else int(v) for v,p in zip(values,digits)])
    return sorted(rows,key=lambda v:v[-2])

def convert(folder):
    events=list(jsonlines(DATA/'events.jsonl'))
    archive,visual,automatic=[source(k,folder) for k in SUMS]
    def rows(raw):return list(csv.reader(raw.decode('utf-8-sig').splitlines()))[1:]
    records=[]
    with zipfile.ZipFile(BytesIO(archive)) as z:
        for v,a in zip(rows(visual),rows(automatic),strict=True):
            if v[:8]!=a[:8] or len(v)!=17 or len(a)!=17:raise ValueError(v[0])
            n=int(v[1]);prefix='Supporting_Data_Set_S1/'+directory(n,v[3])
            source_path,=(p for p in z.namelist() if p.startswith(prefix) and p.endswith('SEMBLANCE_RUPTURE_PATTERN.bp'))
            stf=source_path.replace('SEMBLANCE_RUPTURE_PATTERN','ENERGY_RADIATED_STF')
            pts=samples(z,source_path,[6,6,0,6])
            curve=samples(z,stf,[0,6])
            if pts[0][2]!=0 or pts[-1][2]!=int(v[15]):raise ValueError(('duration',n))
            record=dict(key=identity(v,events),sample=n,lon=float(v[4]),lat=float(v[5]),
                phase=v[7],length=int(v[8]),duration=int(v[15]),auto=int(a[15]),
                points=pts,curve=curve)
            if n in EXCEPTIONS:record['directory']=directory(n,v[3]);record['reported']=v[3]
            records.append(record)
    validate(records)
    return records

def validate(records):
    if len(records)!=56 or {x['sample']for x in records}!=set(range(1,57)) or len({x['key']for x in records})!=56:
        raise ValueError('Missing or duplicate BP samples')
    for x in records:
        if not (0<x['duration']<=600 and 0<x['auto']<=600 and 0<x['length']<=2000 and x['phase']in ('P','P,pP')):
            raise ValueError(('Invalid BP values',x['sample']))
        st={t for t,_ in x['curve']}
        if (not st or len(st)!=len(x['curve']) or min(st)>0 or max(st)<x['duration'] or
            any(not 0<=v<=1 for _,v in x['curve'])):raise ValueError(('Invalid curve',x['sample']))
        if not x['points'] or {0,x['duration']}-{p[2]for p in x['points']}:raise ValueError('Missing endpoints')
        for lon,lat,sec,v in x['points']:
            if sec not in st or not 0<=sec<=x['duration'] or not 0<=v<=1 or abs(lat)>90 or abs(lon)>360:
                raise ValueError(('Invalid maximum',x['sample']))
            if distance(x,dict(lon=lon,lat=lat))>1200:raise ValueError(('Epicentre mismatch',x['sample']))

def publications(samples):
    """The article and its actual companion files each get one identifier."""
    common=dict(authors=['Felipe Vera','Frederik Tilmann','Joachim Saul'],
                attach=[r['key']for r in samples],tags=['bp','rupture','waveform'],model='整理')
    return [
        dict(**common,id=ARTICLE,kind='article',
            title='A Decade of Short‐Period Earthquake Rupture Histories From Multi‐Array Back‐Projection',
            translation='多台阵反投影揭示十余年间大地震的短周期破裂过程',
            journal='Journal of Geophysical Research: Solid Earth',date='2024-01-29',basis='online',
            sources=['Crossref','期刊官网'],url='https://doi.org/'+ARTICLE,
            zh='作者对 2010 至 2022 年间 56 次大地震作多台阵反投影，结合 P 波和部分震例的 pP 波，比较短周期辐射的迁移、持续时间和方向性。破裂长度随震级的变化与基于滑动量的经验关系接近。单个辐射峰的位置与断层最大滑动区未必重合。',
            en='The authors compare short-period radiation in 56 earthquakes using multiple arrays and, where available, depth phases. Rupture length scales similarly to slip-based estimates. Radiation peaks need not coincide with peak slip.'),
        dict(**common,id=DATASET,kind='data',title='A decade of short-period earthquake rupture histories from multi-array back-projection',
            translation='多台阵反投影短周期破裂目录及逐秒成像数据',
            journal='Zenodo',date='2023-01-12',basis='published',sources=['Zenodo'],url='https://zenodo.org/records/10495468',
            zh='S1 提供短周期辐射时序和相干性峰值位置。S2、S3 分别按人工判读和自动识别的结束时刻统计破裂参数。震例页图件来自这一存档，沿用其标注的发表日期，存档版本于 2024 年上传。',
            en='S1 contains radiation time series and semblance maxima. S2 and S3 use visually and automatically picked end times, respectively. The 2024 archive lists a 2023 publication date.')
    ]

def load(index):
    rows=list(jsonlines(FILE))
    validate(rows)
    result={index.bykey[r['key']]:r for r in rows}
    if len(result)!=len(rows):raise ValueError('Ambiguous BP links')
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--import-data',action='store_true',required=True)
    parser.add_argument('--dir',type=Path,default=CACHE/'vera')
    out=convert(parser.parse_args().dir)
    save(FILE,out)
    print('Verified and converted',len(out),'BP examples and',sum(len(r['points'])for r in out),'maxima')
