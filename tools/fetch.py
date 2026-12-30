"""Small, bounded metadata client. Never sends browser cookies or local credentials."""
from __future__ import annotations
import gzip, json, os, sys, time, urllib.parse as url, urllib.request as req, urllib.error as err
from datetime import datetime,timezone,timedelta
from pathlib import Path
from threading import Thread
from concurrent.futures import Future
from io import BytesIO

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'
CONFIG=ROOT/'config'
CACHE=Path(os.environ.get('ATLAS_CACHE',ROOT/'.cache'))
UA='QuakeAtlas/1.0 (+https://github.com/FuerYang0624/QuakeAtlas; earthquake bibliography)'
UTC=timezone.utc
BJ=timezone(timedelta(hours=8))

def now():return datetime.now(UTC).replace(microsecond=0)
def iso(at):return at.astimezone(UTC).isoformat(timespec='seconds').replace('+00:00','Z')
def asdate(s):return datetime.fromisoformat(str(s).replace('Z','+00:00')).astimezone(UTC)
def read(path,default=None):
    try:return json.loads(Path(path).read_text(encoding='utf-8'))
    except FileNotFoundError:return default

def pack(obj):return json.dumps(obj,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def write(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text((data if isinstance(data,str) else pack(data))+'\n',encoding='utf-8')
    tmp.replace(path)

class RateLimited(Exception):pass
def issuer_context():
    """The IGP server sometimes sends a leaf without its public intermediate.
    Complete that chain, still requiring a root in the system trust store."""
    import ssl,hashlib
    ctx=ssl.create_default_context()
    ctx.verify_flags &= ~ssl.VERIFY_X509_PARTIAL_CHAIN
    pem=(ROOT/'tools'/'certs'/'XinNetDVTLSRSACA2025.pem').read_text('ascii')
    intermediate=ssl.PEM_cert_to_DER_cert(pem)
    if hashlib.sha256(intermediate).hexdigest()!='6b44bd0934e37e144307d5de3591344c81482dca70d7d8d6ecb4f59802fc0f85':
        raise ValueError('Unexpected TLS intermediate')
    ctx.load_verify_locations(cadata=intermediate)
    return ctx

def _transfer(path,timeout,size,text):
    r=req.Request(path,headers={'User-Agent':UA,'Accept-Encoding':'gzip'})
    deadline=time.monotonic()+timeout
    extra={'context':issuer_context()}if url.urlsplit(path).netloc=='www.cea-igp.ac.cn' else {}
    with req.urlopen(r,timeout=timeout,**extra) as f:
        # Socket timeouts are per read. A slow upstream must not hold the whole refresh.
        chunks=[];length=0
        while length<=size:
            if time.monotonic()>deadline:raise TimeoutError('transfer budget')
            chunk=f.read1(min(131072,size+1-length))
            if not chunk:break
            length+=len(chunk);chunks.append(chunk)
        raw=b''.join(chunks)
        if len(raw)>size:raise ValueError('payload too large')
        if f.headers.get('Content-Encoding')=='gzip':
            with gzip.GzipFile(fileobj=BytesIO(raw)) as zipped:raw=zipped.read(size+1)
        if len(raw)>size:raise ValueError('payload too large')
        if f.status==204:return None
        return raw.decode('utf-8-sig') if text else json.loads(raw)

def _bounded(path,timeout,size,text):
    # urlopen may try each IP for the entire socket timeout. Include DNS,
    # redirects and slow response headers in one wall-clock allowance.
    done=Future()
    def read_remote():
        try:done.set_result(_transfer(path,timeout,size,text))
        except Exception as error:done.set_exception(error)
    Thread(target=read_remote,daemon=True,name='atlas-http').start()
    return done.result(timeout=timeout)

def get(path, params=None, timeout=35, attempts=3, text=False, size=40_000_000):
    if not path.startswith('https://'):raise ValueError('HTTPS only')
    if params:path+='?'+url.urlencode(params,safe=',:|')
    for i in range(attempts):
        try:
            return _bounded(path,timeout,size,text)
        except err.HTTPError as exc:
            if exc.code==429:raise RateLimited(exc.headers.get('Retry-After','rate limited')) from None
            if exc.code in (400,401,403,404,410,422) or i==attempts-1:raise
        except (OSError,ValueError,TimeoutError):
            if i==attempts-1:raise
        time.sleep(2.5*2**i)

USGS='https://earthquake.usgs.gov/fdsnws/event/1/query'
EMSC='https://www.seismicportal.eu/fdsnws/event/1/query'
CENC='https://www.ceic.ac.cn/data/data.json'
def quakes(source,start,end,magnitude,china=False):
    if source=='cenc':
        # Three bounded attempts (about 65 s including backoff) allow a
        # transient route failure without delaying independent journal feeds.
        # get() never retries 429/4xx access errors and never disables TLS.
        data=get(CENC,timeout=19,attempts=3)
        if not isinstance(data,list) or not data or 'magnitude' not in data[0]:raise ValueError('CENC response')
        return data
    params=dict(starttime=start,endtime=end,minmag=magnitude,limit=19999)
    if china:params.update(minlat=18,maxlat=54,minlon=73,maxlon=135)
    if source=='usgs':
        res=get(USGS,{**params,'format':'geojson','eventtype':'earthquake','orderby':'time-asc'})
    else:
        res=get(EMSC,{**params,'format':'json'})
    if res is None:return []
    if res.get('type')!='FeatureCollection':raise ValueError('invalid catalogue')
    rows=res['features']
    if len(rows)>=19999:raise ValueError('split the time window before ingesting')
    return rows
