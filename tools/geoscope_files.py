"""Small manifest of files actually listed by GEOSCOPE, never speculative URLs."""
from html.parser import HTMLParser
import re
from fetch import asdate

BASE='https://geoscope.ipgp.fr'
ID=r'[a-z0-9][a-z0-9_-]{3,27}'

class Links(HTMLParser):
    """Read anchors, not image tags, user-facing text, comments or JS strings."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.titles=[];self.anchors=set();self.in_title=False
    def handle_starttag(self,tag,attrs):
        if tag=='title':
            self.titles.append('');self.in_title=True
        if tag=='a':
            links=[s for k,s in attrs if k=='href']
            if len(links)==1 and links[0]:self.anchors.add(links[0])
    def handle_endtag(self,tag):
        if tag=='title':self.in_title=False
    def handle_data(self,s):
        if self.in_title:self.titles[-1]+=s

def page(v):
    k=v['id'];year=v['t'][:4]
    if not re.fullmatch(ID,k) or not re.fullmatch(r'20\d\d',year):raise ValueError('GEOSCOPE key')
    return BASE+(f'/seismes/events/{year}/{k}/event.html' if year<'2014'
                 else '/index.php/en/catalog/earthquake-description?seis='+k)

def classify(v,path):
    """Accept exact paths in this record's own archive. Query strings are not assets."""
    year=v['t'][:4];k=v['id']
    if not isinstance(path,str) or not re.fullmatch(ID,k):return
    if path in (f'/seismes/SEED/G/{year}/{k}.seed.gz',f'/seismes/SEED/G/{year}/{k}.data.zip'):
        return 'samples'
    prefix=f'/seismes/events/{year}/{k}/'
    if not path.startswith(prefix):return
    name=path[len(prefix):]
    if year<'2014':
        return {'contenu_du_volume_seed.txt':'segments',k+'.html':'arrival',k+'.pdf':'plot'}.get(name)
    if name in ('carte.jpg','Schemas_couples_plan.jpg'):
        return 'map' if name=='carte.jpg' else 'planes'
    if name in ('seed-content.txt','arrival.html','graphLHZ.pdf','fit.jpg'):
        return {'seed-content.txt':'segments','arrival.html':'arrival','graphLHZ.pdf':'plot','fit.jpg':'records'}[name]
    t=asdate(v['t']).strftime('%Y%m%d_%H%M%S')
    for phase in ('P','S'):
        if re.fullmatch(rf'fit{phase}_or_{phase}{phase}_G_{t}_[A-Z0-9_.-]{{1,128}}\.jpg',name):
            return phase

def valid(v,files):
    return (isinstance(files,dict) and 0<len(files)<=9
            and all(key and classify(v,val)==key for key,val in files.items()))

def parse(v,text):
    doc=Links()
    doc.feed(text);doc.close()
    origin=asdate(v['t'])
    # The legacy and modern titles use normal and nonbreaking spaces respectively.
    # Compare to this agency's clock, not a rounded time from a different catalogue.
    expected=origin.strftime('%Y/%m/%d %H:%M:%S UTC')
    if not any(expected in ' '.join(title.split()) for title in doc.titles):
        raise ValueError('GEOSCOPE origin mismatch')
    result={}
    for link in sorted(doc.anchors):
        path=link.removeprefix(BASE)
        key=classify(v,path)
        if key:
            if key in result and result[key]!=path:raise ValueError('Competing GEOSCOPE links')
            result[key]=path
    if not valid(v,result):raise ValueError('No verified GEOSCOPE file links')
    return result
