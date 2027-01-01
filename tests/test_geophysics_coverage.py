"""Regression tests for old issue identifiers and the independent journal sweep."""
import sys,unittest
from pathlib import Path
from datetime import date
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import china,serials,metadata,update,scope_filter as sc,supplement
from fetch import CONFIG,read

def article(key='dd',local='10866',title='龙门山断裂带西南端地壳电性结构',
            ref=china.DD_PREFIX+'2014.02.002',lang='CN',where='2014, 36(2): 302-318.'):
    root=china.ISSUES[key][1].split('/CN/')[0]
    css=('biaoti' if lang=='CN' else 'biaoti_en') if key=='dd' else 'txt_biaoti'
    return f"""<div class="noselectrow" id="art{local}">
    <a class="{css}" href="{root}/{lang}/{ref}">{title}</a>
    <div class="zuozhe">作者甲, 作者乙</div><div class="kmnjq">{where}</div>
    <div class="white_content zhaiyao">{'地震破裂过程与发震构造。'*12} 10.1234/not-this-work</div></div>"""

class ChineseTables(unittest.TestCase):
    def test_repeated_publisher_doi(self):
        a,=china.toc(article(),'dd')
        b,=china.toc(article(local='10842',title='塔里木西缘明尧勒背斜的弯滑褶皱作用',where='2014, 36(1): 14-27.'),'dd')
        self.assertEqual(a['id'],'ddcn-10866')
        self.assertEqual(b['id'],'ddcn-10842')
        self.assertNotEqual(a['url'],b['url'])
        self.assertTrue(serials.tracked(a))
        self.assertFalse(serials.tracked(dict(a,url=b['url'])))
        self.assertFalse(serials.tracked(dict(a,sources=['OpenAlex'])))
        self.assertFalse(serials.tracked(dict(a,id=china.DD_PREFIX+'2014.02.002')))
        self.assertEqual(read(CONFIG/'work-redirects.json')[china.DD_PREFIX+'2014.02.002'],a['id'])
        self.assertLessEqual(china.DD_SHARED,set(read(CONFIG/'exclude.json')))
        meta='<meta name="citation_journal_title" content="地震地质"><meta name="citation_title" content="'+a['title']+'">'
        self.assertEqual(china.publisher_details(a,meta)['title'],a['title'])
        with self.assertRaises(ValueError):china.publisher_details(b,meta)

    def test_no_reference_dois_and_trusted_legacy_pages(self):
        issue=article('dz','230','利用地震波反演华北地区地壳速度结构','abstract/abstract230.shtml',where='2019 ( 4 ): 1-12.')
        p,=china.toc(issue,'dz')
        self.assertEqual(p['id'],'dzcn-230')
        self.assertTrue(serials.qualifies(p))
        self.assertTrue(serials.tracked(dict(p,id='zgdz-20110307',journal='中国地震',
            url='https://zgdz.ijournals.cn/zgdz/article/abstract/20110307')))
        for bad in [issue.replace('art230','art3'),issue.replace('dizhen.ief.ac.cn','not-a-source.example'),
                    issue.replace('abstract/abstract230.shtml','about.html'),
                    issue.replace('abstract/abstract230.shtml',china.DZ_PREFIX+'2018.04.001'),
                    issue.replace('2019','1999')]:
            with self.assertRaises(ValueError):china.toc(bad,'dz')
        legacy=article(ref='Y2012/V/I3/385',local='10718',where='2012, (3): 385-400.')
        self.assertEqual(china.toc(legacy,'dd')[0]['id'],'ddcn-10718')
        with self.assertRaises(ValueError):china.toc(legacy.replace('/385','/387'),'dd')
        fresh=article(ref=china.DD_PREFIX+'20250006',local='12218',where='2026, 48(4): 921-940.')
        self.assertEqual(china.toc(fresh,'dd')[0]['id'],china.DD_PREFIX+'20250006')
        with self.assertRaises(ValueError):china.toc(fresh.replace('20250006','2025.03.004'),'dd')

    def test_alignment_does_not_depend_on_order_or_machine_translation(self):
        a,=china.toc(article(),'dd')
        name='Electric structure of the crust at the southwestern end of the Longmenshan fault zone'
        match=article(lang='EN',title=name)
        other=article(local='10842',lang='EN',title='Flexural slip in the Mingyaole anticline',where='2014, 36(1): 14-27.')
        china.issue_translation([a],other+match.replace('302','312'),'dd')
        self.assertNotIn('translation',a)
        china.issue_translation([a],other+match,'dd')
        self.assertEqual(a['translation'],name)
        self.assertTrue(a['publisherTitle'])
        oa=dict(id='oa-w123456',title=name,authors=['Wang'],date='2014',journal='地震地质 · Seismology and Geology',kind='article')
        def n(*rows):return list(metadata.Families({r['id']:r for r in rows}).groups())
        self.assertEqual([p['id']for p in n(a,oa)[0]],[a['id'],oa['id']])
        for other in (dict(a,date='2013'),dict(a,publisherTitle=False),dict(a,sources=['Crossref']),dict(a,journal='地震')):
            self.assertEqual(len(n(other,oa)),2)
        self.assertEqual(len(n(a,dict(oa,id='10.1234/different'))),2)
        self.assertEqual(len(n(a,oa,dict(a,id='ddcn-10899',authors=['another']))),3)

class SeismicSweeps(unittest.TestCase):
    def test_terrestrial_observations_and_context(self):
        def candidate(title):
            return serials.candidate(dict(kind='article',title=title,journal=serials.GRL,id='10.1029/2020gl000001'))
        for title in ['The Anatolian crust from receiver functions','Surface-wave tomography of Japan',
                      'A global microseism model for ocean bottom seismometers',
                      'Rupture imaging along a subduction zone','GNSS velocity field of Tibet','地壳速度结构的面波层析成像']:
            p=candidate(title)
            self.assertTrue(p,title)
            self.assertEqual(p['events'],[])
        for title in ['Shear waves in soft tissue for clinical assessment',
                      'Martian crust and receiver functions', 'Carbon storage reservoir characterization using seismic tomography',
                      'Surface acoustic wave sensor for medical applications','The love wave in a piezoelectric device',
                      'Velocity fields and social mobility after lockdown']:
            self.assertFalse(candidate(title),title)
        self.assertEqual(sc.reason(dict(title='Assessing severely affected areas by earthquake using mobile signalling data',
                                        kind='article',journal='地震地质')),'social')

    def test_independent_month_resumes_after_a_partial_run(self):
        self.assertIn('S4210204015',supplement.CORE_VENUES)
        self.assertEqual(len(supplement.CORE_VENUES),21)
        self.assertEqual(update.archive_month(None,date(2027,1,1))[:2],('2026-12-01','2026-12-31'))
        month=2024*12+1
        self.assertEqual(update.archive_month(month,date(2027,1,1)),('2024-02-01','2024-02-29',month-1))
        p=update.Probe('core',{'nextMonth':month})
        def partial(p,ids,start,end,**options):
            p.accept([])
            if start=='2024-02-01':p.issue('incomplete issue page')
        with patch.object(update,'issue_window',side_effect=partial):
            update.core_issues(p,True)
            self.assertEqual(p.status()['nextMonth'],month)
        q=update.Probe('core',p.status())
        with patch.object(update,'issue_window',side_effect=lambda p,*args,**options:p.accept([])):
            update.core_issues(q,True)
            self.assertEqual(q.status()['nextMonth'],month-1)
            r=update.Probe('core',q.status())
            update.core_issues(r,False)
            self.assertEqual(r.status()['nextMonth'],month-1)
