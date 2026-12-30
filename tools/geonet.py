"""Index Shu & Xu (2020), PANGAEA 914110, without copying the GNSS files.

Input is DataCite metadata. Keep original station labels (including leading
zeroes). Coordinates are catalogue locations, never offsets or reference-frame
coordinates. A small bounding box is labelled as such even in the CSV.
"""
from __future__ import annotations
from pathlib import Path
import argparse,gzip,json,re
from metadata import doi
from fetch import CONFIG,write

FILE=CONFIG/'geonet-2011.tsv'
PARENT='10.1594/pangaea.914110'
EVENT=277
N=1221
TITLE='1-Hz PPP displacements at GEONET station {} during the 2011 Tohoku Mw9.0 earthquake'
def member(a):
    a=a.get('attributes') or a
    if not any(r.get('relationType')=='IsPartOf' and r.get('relatedIdentifierType')=='DOI' and
               doi(r.get('relatedIdentifier'))==PARENT for r in a.get('relatedIdentifiers') or []):return
    key=doi(a.get('doi'))
    name=(a.get('titles')or[{}])[0].get('title','')
    s=re.fullmatch(re.escape(TITLE).replace(r'\{\}',r'([0-9]{4})'),name)
    if not (s and a.get('publisher')=='PANGAEA' and a.get('state')=='findable' and
            a.get('types',{}).get('resourceTypeGeneral')=='Dataset' and
            re.fullmatch(r'10\.1594/pangaea\.[0-9]{6}',key)):
        raise ValueError('Unexpected GEONET member '+key)
    loc,=a['geoLocations']
    if point:=loc.get('geoLocationPoint'):
        lat,lon=float(point['pointLatitude']),float(point['pointLongitude'])
        method='point'
    else:
        box=loc['geoLocationBox']
        s0,n,w,e=[float(box[d])for d in ('southBoundLatitude','northBoundLatitude','westBoundLongitude','eastBoundLongitude')]
        if not (0<=n-s0<.0001 and 0<=e-w<.0001):raise ValueError('Unexpected GEONET extent')
        lat,lon,method=(s0+n)/2,(w+e)/2,'box-center'
    return s[1],key,lat,lon,method

def checked(rows):
    ids=set();labels=set();result=[]
    for code,k,y,x,source in rows:
        if (code in labels or k in ids or not re.fullmatch('[0-9]{4}',code) or
            not re.fullmatch(r'10\.1594/pangaea\.[0-9]{6}',k) or
            not 20<=float(y)<=48 or not 120<=float(x)<=155 or source not in ('point','box-center')):
            raise ValueError('Invalid or duplicate GEONET station '+code)
        labels.add(code);ids.add(k)
        result.append([code,k,round(float(y),6),round(float(x),6),source])
    if len(result)!=N:raise ValueError('Incomplete GEONET collection '+str(len(result)))
    return sorted(result)

def generate(works,write_site):
    rows=checked(s.split('\t')for s in FILE.read_text().splitlines()if s and not s.startswith('#'))
    csv=['station,latitude_deg,longitude_deg,position_source,station_doi,collection_doi']
    keys={k:p for k,p in works.items() if k.startswith('10.1594/pangaea.')}
    n=0
    for code,k,y,x,source in rows:
        p=keys.get(k)
        if not p:continue # honour a withdrawal, never reinsert a site from the table
        if p.get('events')!=[EVENT] or p['title']!=TITLE.format(code) or p['kind']!='data' or p['journal']!='PANGAEA':
            raise ValueError('GEONET event or station identity mismatch '+k)
        n+=1
        csv.append(f'GEONET-{code},{y:.6f},{x:.6f},{source},https://doi.org/{k},https://doi.org/{PARENT}')
    if not n:return {}
    parent=keys.get(PARENT)
    if parent and (parent.get('events')!=[EVENT] or parent.get('kind')!='data' or parent['title']!=TITLE.replace('station {}','stations')):
        raise ValueError('Unexpected GEONET collection identity')
    write_site('collections/geonet-2011.csv','\r\n'.join(csv)+'\r\n')
    return dict(event=EVENT,doi=PARENT,count=n,total=N,collection=bool(parent))

def extract(paths):
    rows={}
    for path in paths:
        raw=json.loads(gzip.decompress(path.read_bytes()))
        if isinstance(raw,dict):raw=raw.get('page',raw)['data']
        for a in raw:
            v=member(a)
            if not v:continue
            if rows.setdefault(v[1],v)!=v:raise ValueError('Conflicting station versions')
    lines=['# Shu & Xu (2020) https://doi.org/'+PARENT+' CC BY 4.0 https://creativecommons.org/licenses/by/4.0/',
           '# station\tstation_DOI\tlatitude_deg\tlongitude_deg\tDataCite_location_or_derived_center']
    for code,key,y,x,method in checked(rows.values()):
        lines.append(f'{code}\t{key}\t{y:.6f}\t{x:.6f}\t{method}')
    return '\n'.join(lines)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder',type=Path,help='DataCite page cache containing IsPartOf and geoLocations')
    args=cli.parse_args()
    write(FILE,extract(sorted(args.folder.glob('*.gz'))))
