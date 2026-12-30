"""Local fixtures for event-specific source products and failure isolation."""
from pathlib import Path
from unittest.mock import patch
import sys,unittest,json,hashlib,base64,copy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import source_products as s
from update import Probe

def response(rows):
    html='<table><tr>'+''.join(f'<th>{v}</th>' for v in s.COLUMNS)+'</tr></table>'
    value={'x':{'container':html,'data':list(zip(*rows))}}
    return '<script type="application/json">'+json.dumps(value)+'</script>'

def frame(body):
    raw=body.encode()
    return dict(length=len(raw),sha256=base64.b64encode(hashlib.sha256(raw).digest()).decode())

def sample(code='ustest0001',number=1):
    stamp=1700000000000
    label=code+'_'+str(number)
    props=dict(eventsource='us',eventsourcecode=code[2:],segments='2')
    row=dict(id=f'urn:usgs-product:us:finite-fault:{label}:{stamp}',status='UPDATE',type='finite-fault',
             source='us',code=label,updateTime=stamp,properties=props,
             contents={name:dict(url=s.prefix(label,stamp)+name,length=50)
                       for name in ['complete_inversion.fsp','moment_rate.mr']})
    return dict(id=code,geometry=dict(coordinates=[75,30,23]),
                properties=dict(products={'finite-fault':[row]},ids=','+code+',',type='earthquake',
                                mag=7.2,time=stamp-5000,updated=stamp,types=',finite-fault,'))

class Products(unittest.TestCase):
    def test_response_page_needs_exact_link_time_and_location(self):
        record=['Test','2024-02-03 12:10:25',7.2,20,'ustest0001',32,77,
                "<a href='https://comet.nerc.ac.uk/earthquakes/ustest0001.html'>Link</a>",'2024-02-03','']
        x=s.responses(response([record]))['ustest0001']
        self.assertTrue(s.same(x,dict(x,lat=32.1,lon=77.05,t='2024-02-03T12:10:30Z')))
        for bad in [dict(x,id='ustest0002'),dict(x,lat=35),dict(x,t='2024-02-03T12:15:00Z')]:
            self.assertFalse(s.same(x,bad))
        for html in [response([record,record]),response([record]).replace('comet.nerc','example'),
                     response([record]).replace('Data','Unverified'),response([record]).replace('0001.html','0009.html')]:
            with self.assertRaises(ValueError):s.responses(html)

    def test_distinct_models_and_original_file_hosts(self):
        item=sample();wanted=s.comcat(item)
        other=sample(number=2)['properties']['products']['finite-fault'][0]
        for name,entry in other['contents'].items():entry['url']=s.prefix(other['code'],other['updateTime'],True)+name
        item['properties']['products']['finite-fault'].append(other)
        m=s.details(item,wanted)['models']
        self.assertEqual(len(m),2)
        self.assertIn('/product/finite-fault/',s.url(m[0],'moment_rate.mr'))
        self.assertIn('/pdl/products/',s.url(m[1],'moment_rate.mr'))
        with self.assertRaises(ValueError):s.url(m[0],'surface_deformation.disp')
        with self.assertRaises(ValueError):s.details(item,dict(wanted,updated=wanted['updated']+1))
        other['contents']['complete_inversion.fsp']['url']='https://example.net/some.fsp'
        with self.assertRaises(ValueError):s.details(item,wanted)
        other['properties']['eventsourcecode']='other000'
        with self.assertRaises(ValueError):s.details(item,wanted)

    def test_legacy_files_and_exact_aliases(self):
        item=sample();p=item['properties']['products']['finite-fault'][0]
        p['contents']={name:dict(url=s.prefix(p['code'],p['updateTime'])+name,length=212)
                       for name in ['web1/test0001.fsp','web2/test0001.mr','web1/../../test.png','web/test.html']}
        m=s.details(item,s.comcat(item))['models'][0]
        self.assertTrue(m['archive'])
        self.assertEqual(m['files'],['web1/test0001.fsp','web2/test0001.mr'])
        item['id']='official20100227063411530_30'
        with self.assertRaises(ValueError):s.details(item,s.comcat(item))
        item['properties']['ids']+=item['id']+','
        self.assertEqual(s.details(item,s.comcat(item))['models'][0],m)

    def test_moment_rate_mass_headers_and_checksum(self):
        text='dt: 1\nTime[s] Moment_Rate [Nm/s]\n0 0\n1 10\n2 80\n3 10\n4 0\n'
        r=s.moment_rate(text,frame(text),100)
        self.assertEqual([r[k]for k in ('t5','t95','at','duration')],[1,3,2,2])
        self.assertEqual(r['trace'],[0,125,1000,125,0])
        self.assertTrue(r['header'])
        old='0 0\n1 1e8\n2 8e8\n3 1e8\n4 0\n'
        self.assertFalse(s.moment_rate(old,frame(old),100)['header'])
        with self.assertRaises(ValueError):s.moment_rate(text,frame(old),100)
        with self.assertRaises(ValueError):s.moment_rate(text,frame(text),10)
        for v in [text.replace('2 80','2 nan'),text.replace('3 10','3 -10'),
                  text.replace('3 10','5 10'),text.replace('Nm/s','ft')]:
            with self.assertRaises(ValueError):s.moment_rate(v,frame(v),100)

    def test_zero_moment_omits_plot_preserves_original_link(self):
        item=sample()
        p=item['properties']['products']['finite-fault'][0]
        p['properties'].update({'scalar-moment':'0.0000','derived-magnitude-type':'Mw','derived-magnitude':'0.0000'})
        p['contents']['moment_rate.mr']['sha256']='not applicable'
        row=s.details(item,s.comcat(item))
        s.add_traces(row,item,{},lambda m:self.fail('invalid scalar must not trigger a request'))
        v=row['models'][0]
        self.assertNotIn('rate',v)
        self.assertNotIn('mw',v)
        self.assertTrue(s.url(v,'moment_rate.mr').endswith('/moment_rate.mr'))

    def test_incomplete_inventory_or_broken_detail_cannot_erase_known_records(self):
        raw=[sample('ustest%04d'%n)for n in range(160)]
        body=dict(type='FeatureCollection',metadata={'status':200},features=raw)
        prior=[s.details(p,s.comcat(p))for p in raw]
        cache=copy.deepcopy(prior)
        raw[0]['properties']['updated']+=1
        with patch.object(s,'jsonlines',return_value=prior),patch.object(s.time,'sleep'),patch.object(s,'get',side_effect=[body,ValueError()]):
            p=Probe('finite');result={}
            s.update_finite(p,result)
            self.assertEqual(result['models'],cache)
            self.assertEqual(p.status()['status'],'partial')
            self.assertEqual(p.priority['pending'],1)
        with patch.object(s,'get',return_value=dict(body,features=raw[:1])):
            result={}
            with self.assertRaises(ValueError):s.update_finite(Probe('finite'),result)
            self.assertNotIn('models',result)
        with self.assertRaises(ValueError):s.inventory(dict(body,features=[raw[0],raw[0]]))

    def test_deep_rechecks_resume_through_regular_runs(self):
        raw=[sample('ustest%04d'%n)for n in range(160)]
        prior=[s.details(p,s.comcat(p))for p in raw]
        body=dict(type='FeatureCollection',metadata={'status':200},features=raw)
        p=Probe('finite')
        with patch.object(s,'jsonlines',return_value=prior),patch.object(s.time,'sleep'),patch.object(s,'get',side_effect=[body]+raw[:6]):
            s.update_finite(p,{},True)
        q=Probe('finite',p.status())
        with patch.object(s,'jsonlines',return_value=prior),patch.object(s,'get',return_value=body) as get:
            s.update_finite(q,{})
            self.assertEqual(get.call_count,1)
        r=Probe('finite',q.status())
        with patch.object(s,'jsonlines',return_value=prior),patch.object(s.time,'sleep'),patch.object(s,'get',side_effect=[body]+raw[6:12]):
            s.update_finite(r,{},True)
            self.assertEqual(r.priority['history'],raw[11]['id'])
            self.assertEqual(r.status()['status'],'ok')
