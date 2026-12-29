import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from update import Probe
from priority_doi import parse,request

class ExactLookup(unittest.TestCase):
    def setUp(self):
        self.tasks={k:Probe(k) for k in ['cr','earth','oa','dc','core','rotate','venues']}
        self.key='10.1029/2023jb027260'
        self.message={'DOI':self.key,'title':['A rupture history from multi-array back-projection'],
             'type':'journal-article','container-title':['JGR'],'published':{'date-parts':[[2024,1,29]]},
             'abstract':'Seismic arrays were used to locate the main sources of short period radiation during a set of large offshore earthquakes.'}

    def test_only_doi(self):
        self.assertEqual(parse('https://doi.org/10.1029/2023JB027260'),self.key)
        self.assertEqual(parse('doi: 10.31223/osf.io/test'),'10.31223/osf.io/test')
        for s in ['http://example.org/10.1029/abc','10.1029/book/../chapter','10.1029/a#b','10.1029/a?pass=1',
                  '10.1029/a,10.1000/b','10.1029/a|b','10.1029/a%20b','10.1010/1\nabc']:
            with self.assertRaises(ValueError):parse(s)
    def test_registration_and_no_auto_association(self):
        with patch('priority_doi.get',return_value={'message':self.message})as net,patch('priority_doi.lookup')as oa:
            row,=request(self.key,self.tasks)
            self.assertNotIn('events',row)
            self.assertEqual(row['id'],self.key)
            self.assertEqual(net.call_args.args[0],'https://api.crossref.org/works/'+self.key)
            oa.assert_not_called()
    def test_wrong_identifier_does_not_replace_requested_one(self):
        self.message['DOI']='10.1029/different'
        with patch('priority_doi.get',return_value={'message':self.message}),patch('priority_doi.lookup',return_value=[{'doi':'10.1029/other','is_retracted':True}]):
            self.assertEqual(request(self.key,self.tasks),[])
            self.assertEqual(self.tasks['oa'].notices,{})
    def test_no_retry_on_provider_limit(self):
        for k in ('rotate','core','dc'):self.tasks[k].issue('HTTP 429')
        with patch('priority_doi.get')as net,patch('priority_doi.lookup')as oa:
            self.assertEqual(request(self.key,self.tasks),[])
            net.assert_not_called();oa.assert_not_called()
    def test_datacite_is_a_fallback(self):
        k='10.5281/zenodo.10495468'
        data={'data':{'attributes':{'doi':k,'state':'findable','titles':[{'title':'A catalogue of seismic rupture histories'}],
                 'creators':[{'name':'Vera, Felipe'}],'types':{'resourceTypeGeneral':'Dataset'},'publicationYear':2023,
                 'publisher':'Zenodo','dates':[{'date':'2023-01-12','dateType':'Issued'}]}}}
        with patch('priority_doi.get',side_effect=[TimeoutError(),data]),patch('priority_doi.lookup',return_value=[]):
            item,=request(k,self.tasks)
            self.assertEqual((item['kind'],item['id']),('data',k))
