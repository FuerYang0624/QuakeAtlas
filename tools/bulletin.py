"""Read page-sized, public results of the NEDC/CENC quick bulletin (Beijing time)."""
from fetch import *
from html import unescape
import re
PAGE='https://data.earthquake.cn/datashare/report.shtml'
def fetch_page(year,area,threshold,page=1,until=None,*,attempts=3,maximum=10):
    p=dict(PAGEID='earthquake_subao',begtime=f'{year}-01-01',endtime=until or f'{year}-12-31',
          minM=threshold,maxM=maximum,locationselect=area,catalog_PAGENO=page)
    s=get(PAGE,p,text=True,timeout=35,attempts=attempts)
    match=re.search(r'共\s*(\d+)\s*条.*?当前第\s*(\d+)\s*页/共\s*(\d+)\s*页',' '.join(unescape(re.sub('<[^>]+>',' ',s)).split()))
    if not match:raise ValueError('unrecognized pagination')
    n,current,pages=map(int,match.groups())
    if current!=page or pages>250:raise ValueError('invalid page '+str(current))
    results=[]
    for row in re.findall(r'<tr\b[^>]*\bglobal_rowindex\s*=.*?</tr>',s,re.I|re.S):
        values=[unescape(re.sub('<[^>]+>', '', x)).strip() for x in re.findall('<td[^>]*>(.*?)</td>',row,re.I|re.S)]
        if len(values)==9 and not values[1]:values.pop(1)
        if len(values)!=8:raise ValueError(str(len(values))+' columns')
        num,date,lon,lat,dep,mag,place,kind=values
        if '...' in place:
            expanded=re.search(r"wx_tip\('([^']{1,128})'",row)
            if expanded:place=unescape(expanded[1])
        if kind!='天然地震':continue
        if date[:4]!=str(year) or not threshold<=float(mag)<=maximum:raise ValueError('date/magnitude mismatch')
        date=datetime.strptime(date,'%Y-%m-%d %H:%M:%S').isoformat(sep=' ')
        results.append(dict(id='NE.'+re.sub('[^0-9]','',date),time=date,longitude=float(lon),latitude=float(lat),
            depth=None if dep in ('','—','--','-') else float(dep),magnitude=float(mag),location=place,domestic=area=='china'))
    if n>0 and not results:raise ValueError('empty results')
    return results,n,pages

def history():
    folder=CACHE/'bulletins'
    for area,mag in [('china',4.5),('foreign',6.5)]:
        for year in range(now().year,2009,-1):
            seen={};total=0;end=None
            for no in range(1,85):
                dst=folder/f'{area}-{year}-{no}.json'
                if dst.exists():r,n,pages=read(dst)
                else:
                    time.sleep(3.3)
                    try:
                        r,n,pages=fetch_page(year,area,mag,until=end)
                        write(dst,[r,n,pages])
                    except RateLimited:return
                    except Exception as exc:
                        print(area,year,no,type(exc).__name__,str(exc)[:90],flush=True)
                        break
                if no==1:
                    total=n
                    print(area,year,n,pages,r[0]['location'] if r else '',flush=True)
                for v in r:seen[v['id']]=v
                if n<=20 or not r:break
                until=datetime.strptime(r[-1]['time'],'%Y-%m-%d %H:%M:%S').date().isoformat()
                if until==end:
                    print('dense day',until,flush=True)
                    until=(datetime.fromisoformat(end)-timedelta(days=1)).date().isoformat()
                if until[:4]!=str(year):break
                end=until
            print('total',len(seen),'of',total,flush=True)
if __name__=='__main__':history()
