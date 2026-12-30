"""Reconcile the Fadil et al. (2023) Myanmar earthquake series on DR-NTU.

The 77 waveform deposits have an identical main title but different event
numbers. The 86 gCAP summaries are files under a single separate DOI.
Only distribute the identifiers, catalogue labels and links, never the files.
"""
from __future__ import annotations
import argparse,csv,gzip,io,json,re,time
from datetime import datetime
from pathlib import Path
from fetch import get,CONFIG,pack,write,read
from metadata import doi

PAPER='10.1785/0120220195'
SUPP='10.21979/n9/vm0orm'
TITLE='Active faults revealed and new constraints on their seismogenic depth from a high-resolution regional focal mechanism catalog in Myanmar (2016-2021)'
PREFIX='10.21979/n9/'
HOST='https://researchdata.ntu.edu.sg'
KEYS=set(range(1,87))
NO_DATA=set(range(1,9))|{10}
FILE=CONFIG/'myanmar-gcap.tsv'
CSV='collections/myanmar-gcap.csv'
def summary_pdf(file_id):
    return HOST+'/api/access/datafile/'+str(file_id)

def validate(rows):
    if len(rows)!=86 or {n for n, *_ in rows}!=KEYS:
        raise ValueError('Incomplete Myanmar earthquake file list')
    seen=set();datasets=set();timestamps=set()
    for n,stamp,file_id,code,count in rows:
        if type(n)!=int or type(file_id)!=int or type(count)!=int or file_id<=0 or file_id in seen:
            raise ValueError('Invalid or duplicate Dataverse file ID')
        seen.add(file_id)
        if stamp:
            if (not re.fullmatch(r'20(?:1[6-9]|2[012])\d{4}_\d{4}',stamp) or stamp in timestamps or
                    datetime.strptime(stamp,'%Y%m%d_%H%M').strftime('%Y%m%d_%H%M')!=stamp):
                raise ValueError('Invalid or duplicate event label')
            timestamps.add(stamp)
        if n in NO_DATA:
            if code or count:raise ValueError('Unexpected waveform DOI without a verified release')
        else:
            if (not stamp or not re.fullmatch('[a-z0-9]{6}',code) or PREFIX+code==SUPP or
                    code in datasets or not 0<count<1000):
                raise ValueError('Missing or duplicate waveform release')
            datasets.add(code)
    if len(datasets)!=77 or sum(row[4] for row in rows)!=5495:
        raise ValueError('Changed waveform inventory')
    return sorted(rows)

def dataset(response,key):
    data=response['data']
    version=data['latestVersion']
    if (response['status']!='OK' or doi(data['persistentUrl'])!=key or version['versionState']!='RELEASED'
        or version.get('license',{}).get('name')!='CC BY-NC 4.0' or
        any(f.get('restricted',True)for f in version['files'])):
        raise ValueError('Dataset identity, licence or public access changed')
    return version['files']

def inventory(entries,supplement,inspect,labels=None):
    pdf={};waves={};labels=labels or {}
    for f in dataset(supplement,SUPP):
        doc=f['dataFile']
        match=re.fullmatch(r'(\d{2})_summary\.pdf',doc['filename'])
        if (not match or doc['contentType']!='application/pdf' or doc['filesize']<=0 or int(match[1])in pdf):
            raise ValueError('Unexpected summary file')
        pdf[int(match[1])]=doc['id']
    if set(pdf)!=KEYS:raise ValueError('Missing inversion summary')
    results=entries['data']
    if results['total_count']!=len(results['items']) or results['total_count']!=78:
        raise ValueError('Changed collection or truncated search')
    for record in results['items']:
        k=doi(record['global_id'])
        if k==SUPP:continue
        match=re.search(r'SAC files for Event #(\d+): (\d{8}_\d{4})\s*$',record['description'])
        if not (match and k.startswith(PREFIX) and record['name']=='Related Data for: '+TITLE
                and record['authors']==['Wardah Fadil'] and doi(record['url'])==k
                and 'EOS-DMH-MEC' in record['description']):
            raise ValueError('Unverified waveform citation')
        num=int(match[1])
        if num in waves or num in NO_DATA or num not in KEYS or labels.get(num,match[2])!=match[2]:
            raise ValueError('Event number or timestamp conflict')
        files=dataset(inspect(k,num),k)
        if (not files or len(files)!=record['fileCount'] or
             len({entry['dataFile']['id'] for entry in files})!=len(files) or
             any(q['dataFile']['filesize']<=0 for q in files)):
            raise ValueError('Unexpected number of waveform files')
        waves[num]=(match[2],k[len(PREFIX):],len(files))
    return validate([[n,waves.get(n,(labels.get(n,''),))[0],pdf[n],
                      *waves.get(n,('', '',0))[1:]] for n in sorted(KEYS)])

def load():
    rows=[]
    for line in FILE.read_text(encoding='utf-8').splitlines():
        if not line or line.startswith('#'):continue
        n,stamp,file_id,code,count=line.split('\t')
        rows.append([int(n),stamp,int(file_id),code,int(count)])
    return validate(rows)

def generate(library,write_site):
    """Use a single display group, with an explicit event index in the reader."""
    rows=load()
    keys={PREFIX+code for _,_,_,code,_ in rows if code}
    if not (keys.intersection(library) or SUPP in library):return {}
    if not keys.issubset(library) or SUPP not in library or PAPER not in library:
        return {} # Don't block an update after a withdrawal.
    for k in keys|{SUPP}:
        p=library[k]
        if p['kind']!='data' or p['events'] or not p['title'].endswith(TITLE):
            return {}
    stream=io.StringIO()
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow(['event_number','author_label','inversion_summary_pdf','waveform_doi','waveform_file_count',
                     'waveform_url','supplement_doi','paper_doi','source','license'])
    for n,stamp,file_id,code,count in rows:
        key=PREFIX+code if code else ''
        writer.writerow([n,stamp,summary_pdf(file_id),key,count if key else '',
            'https://doi.org/'+key if key else '',SUPP,PAPER,'W. Fadil / DR-NTU (Data)','CC BY-NC 4.0'])
    write_site(CSV,stream.getvalue())
    return dict(article=PAPER,supplement=SUPP,prefix=PREFIX,path=CSV,rows=rows)

def collect(cache,labels):
    cache.mkdir(exist_ok=True,parents=True)
    def payload(key,num):
        dest=cache/(str(num)+'.gz')
        if dest.is_file():return json.loads(gzip.decompress(dest.read_bytes()))
        time.sleep(4)
        response=get(HOST+'/api/datasets/:persistentId/',{'persistentId':'doi:'+key.upper()},timeout=55)
        dataset(response,key)
        dest.write_bytes(gzip.compress(pack(response).encode()))
        return response
    query={'q':'"high-resolution regional focal mechanism catalog in Myanmar"','type':'dataset','per_page':100}
    entries=get(HOST+'/api/search',query,timeout=45)
    return inventory(entries,payload(SUPP,'summary'),payload,labels)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--cache',type=Path,required=True)
    cli.add_argument('--write',action='store_true')
    options=cli.parse_args()
    labels={n:stamp for n,stamp,*_ in load() if stamp} if FILE.exists()else {}
    table=collect(options.cache,labels)
    print(len(table),'inversions,',sum(bool(row[3])for row in table),'waveform DOIs')
    if options.write:
        write(FILE,'# event\tlabel\tdataverse_file\twaveform_suffix\tfiles\n'+
              '\n'.join('\t'.join(map(str,row)) for row in table))
