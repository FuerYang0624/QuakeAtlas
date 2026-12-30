"""Registration, independent abstract index and publisher identity checks."""
import unittest,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import europe_pmc as ep, isc_cn, serials, update

def sample(i=1,kind='Journal Article'):
    return {'source':'MED','id':str(i),'title':'Geodetic constraints on fault rupture.',
            'journalInfo':{'journal':{'issn':'0027-8424','essn':'1091-6490'}},
            'doi':f'10.1073/pnas.20212{i:04d}', 'authorString':'A. Author, B. Author',
            'firstPublicationDate':'2024-12-04','pubTypeList':{'pubType':[kind]}}

class Secondary(unittest.TestCase):
    def test_article_identity(self):
        self.assertEqual(set(ep.BY_ISSN.values()),ep.SELECT)
        p=ep.convert(sample())
        self.assertEqual(serials.venue(p),'pnas')
        self.assertEqual(p['date'],'2024-12-04')
        self.assertEqual(p['sources'],['Europe PMC'])
        self.assertEqual(p['authors'],['A. Author','B. Author'])
        for kind in ['News','Published Erratum','Retracted Publication','Comment','Preprint']:
            self.assertIsNone(ep.convert(sample(kind=kind)))
        self.assertIsNone(ep.convert(dict(sample(),isRetracted='Y')))
        for bad in [{'doi':None},{'doi':'bad'},{'journalInfo':{}},
            {'journalInfo':{'journal':{'issn':'0027-8424','essn':'1944-8007'}}}]:
            self.assertIsNone(ep.convert(dict(sample(),**bad)))

    def test_stalled_page_does_not_skip_other_journals(self):
        previous='2026-11-30T12:00:00Z'
        p=update.Probe('europe',{'success':previous})
        groups=[['1944-8007'],['0027-8424']]
        done={'hitCount':1,'resultList':{'result':[sample()]}}
        with patch.object(ep,'batches',return_value=groups),patch.object(ep,'get',
                side_effect=[TimeoutError(),TimeoutError(),done]) as request,patch.object(ep.time,'sleep'):
            ep.monitor(p,True)
        self.assertEqual(p.status()['status'],'partial')
        self.assertEqual(p.total,1)
        self.assertEqual(p.status()['success'],previous)
        self.assertEqual(request.call_args_list[0].args[1],request.call_args_list[1].args[1])
        self.assertIn('0027-8424',request.call_args_list[2].args[1]['query'])

    def test_recover_page_once_and_respect_backoff(self):
        for err in (ep.RateLimited('1'),ep.err.HTTPError('https://example.org/',403,'forbidden',{},None)):
            with patch.object(ep,'get',side_effect=err)as req,patch.object(ep.time,'sleep'):
                with self.assertRaises(type(err)):ep.monitor(update.Probe('europe'),False)
                self.assertEqual(req.call_count,1)
        done={'hitCount':1,'resultList':{'result':[sample()]}}
        probe=update.Probe('europe')
        with patch.object(ep,'get',side_effect=[ep.err.HTTPError('https://example.org/',504,'timeout',{},None),done]),patch.object(ep.time,'sleep'):
            ep._group(probe,'q',ep.time.monotonic())
        self.assertEqual(probe.status()['status'],'ok')
        self.assertEqual(probe.total,1)

    def test_walk_all_pages(self):
        first={'hitCount':3,'resultList':{'result':[sample(),sample(2,'News')]},'nextCursorMark':'page2'}
        last={'hitCount':3,'resultList':{'result':[sample(3,'Retracted Publication')]}}
        for after,ok in [(last,True),(first,False)]:
            p=update.Probe('europe',{})
            with patch.object(ep,'get',side_effect=[first,after])as call,patch.object(ep.time,'sleep'),patch.object(ep,'batches',return_value=[ep.BY_ISSN]):
                ep.monitor(p,True)
            self.assertEqual(p.status()['status'],'ok' if ok else 'partial')
            self.assertEqual(len(p.rows),1)
            self.assertEqual(p.notices,{sample(3)['doi']:{'source':'Europe PMC'}}if ok else {})
            self.assertEqual(call.call_args.args[1]['cursorMark'],'page2')
            for token in ['UPDATE_DATE:', 'FIRST_PDATE:', 'FIRST_IDATE:', 'TITLE_ABS:', 'ISSN:1091-6490']:
                self.assertIn(token,call.call_args.args[1]['query'])

    def test_all_registered_issns_in_bounded_requests(self):
        import urllib.parse
        self.assertTrue(ep.CORE<=ep.SELECT)
        parts=list(ep.batches())
        self.assertCountEqual([v for part in parts for v in part],ep.BY_ISSN.keys())
        self.assertTrue({'0094-8276','0027-8424','0012-821X'}<=set(parts[0]))
        self.assertIn('AGU Advances',ep.SELECT)
        self.assertIn('npj Natural Hazards',ep.SELECT)
        p=update.Probe('europe',{})
        result={'hitCount':0,'resultList':{'result':[]}}
        with patch.object(ep,'get',return_value=result) as get,patch.object(ep.time,'sleep'):
            ep.monitor(p,True)
        self.assertEqual(get.call_count,len(parts))
        for call in get.call_args_list:
            self.assertLess(len(urllib.parse.urlencode(call.args[1])),4800)
        for journal in ep.SELECT:
            self.assertEqual(sum(any(ep.BY_ISSN[k]==journal for k in part)for part in parts),1)

    def test_changed_total_does_not_advance_window(self):
        p=update.Probe('europe',{})
        pages=[{'hitCount':n,'resultList':{'result':[sample(n)]},'nextCursorMark':'c'}for n in (2,1)]
        with patch.object(ep,'get',side_effect=pages),patch.object(ep.time,'sleep'):
            ep._group(p,'query',ep.time.monotonic())
        self.assertEqual('partial',p.status()['status'])
        self.assertEqual(len(p.rows),1)

    def test_indirect_title_requires_multiple_signals(self):
        p=ep.convert(sample())
        p.update(title='Tunable controls on near-critical triggering in nanoporous clastic materials')
        for a,b in [(False,['labrock','sequence']),(True,['sequence']),(True,['labrock']),(True,['labrock','bad'])]:
            self.assertFalse(serials.qualifies(dict(p,abstractAvailable=a,scopeSignals=b)))
        self.assertTrue(serials.qualifies(dict(p,abstractAvailable=True,scopeSignals=['labrock','sequence'])))
        for name in ['Earthquake crisis and urban health in Nepal',
                     'A tsunami of infections after an earthquake',
                     'New evidence of coseismic deformation and earthquake rupture: REPLY',
                     'Seismic assessment of reinforced concrete buildings']:
            self.assertFalse(serials.candidate(dict(p,title=name,journal='Scientific Reports')),name)

    def test_edition_not_reference(self):
        p=ep.convert(sample())
        p.update(id='10.6038/cjg2021abc1',journal='地球物理学报',date='2021')
        fields={'dc.title':['震源破裂的大地测量约束'],'dc.title-en':[p['title']],
                'dc.identifier':[p['id']],'dc.publisher':[p['journal']]}
        ref='2021-11-2310'
        paper=isc_cn.from_journal(p,fields,ref)
        self.assertTrue(paper['publisherTitle'])
        self.assertEqual(paper['translation'],fields['dc.title'][0])
        for field,value in [('dc.identifier',['10.6038/different',p['id']]),('dc.publisher',['别刊']),
                            ('dc.title-en',['Geodetic methods for volcano monitoring']),('dc.date',['2020-02-03'])]:
            self.assertIsNone(isc_cn.from_journal(p,{**fields,field:value},ref))
        self.assertIsNone(isc_cn.from_journal(p,fields,'2021-11-2310/../'))
        self.assertIsNone(isc_cn.from_journal(p,fields,'2018-11-2310'))
