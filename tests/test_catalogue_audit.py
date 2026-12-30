"""Test journal receipts, independent time windows and secondary issue parsers."""
import gzip,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import catalogue_audit as ca
import audit_serials as ar
import china, update, dzyj, serials as sr
from fetch import read,write,pack

class Catalogue(unittest.TestCase):
    def test_inventory_and_current_selected_counts(self):
        snapshot=read(ca.REPORT)
        c=ca.compact(snapshot,[dict(kind='article',journal=ca.serials.GRL),
                               dict(kind='preprint',journal=ca.serials.GRL),
                               dict(kind='article',journal='地震学报 · Acta Seismologica Sinica')])
        rows={row[0]:row for row in c['rows']}
        self.assertEqual(rows[ca.serials.GRL][6],[[ca.serials.GRL,1]])
        self.assertEqual(rows['地震学报'][6][0][1],1)
        for title,issns in ca.registry().values():
            self.assertEqual(ca.title_id(title),issns[0])
        for name,ids in ca.groups().items():
            self.assertEqual(tuple(ids),ar.identifiers(name))
        self.assertFalse(set(i for _,ids in ca.registry().values() for i in ids)-set().union(*ca.groups().values()))
        for code in ('grl','epsl','pnas'):
            title=ca.serials.VENUES[code][0]
            self.assertEqual(rows[title][2],list(range(snapshot['start'],snapshot['through']+1)))
            self.assertGreater(rows[title][3],9000)

    def test_does_not_certify_unchecked_year(self):
        data=read(ca.REPORT)
        row=data['journals']['0094-8276']
        self.assertIn(2011,row['checked'])
        data['groups']['grl'].pop('2011')
        with self.assertRaises(ValueError):ca.verify(data)
        # A newly added ISSN cannot inherit a previous audit.
        with patch.object(ca,'registry',return_value={'0094-8276':('GRL',['0094-8276','9999-7777'])}):
            self.assertEqual(ca.compact(read(ca.REPORT))['rows'][0][2],[])
        for field in ('unassigned','recovered','crossref','openalex'):
            other=read(ca.REPORT);other[field]+=1
            with self.assertRaises(ValueError):ca.verify(other)

    def test_basic_paging_no_cursor_and_no_unverified_checkpoints(self):
        ids=ca.sources('core')
        self.assertIsNotNone(ca.sources('extra').get('S108821158'))
        self.assertTrue(all(ca.title_id(v) for v in ca.sources('extra').values()))
        item=dict(type='article',publication_date='2023-06-01',
                  primary_location=dict(source=dict(id='S36624081',issn=['0094-8276'])))
        page=dict(meta=dict(count=101),results=[dict(item,id='W'+str(i))for i in range(100)])
        final=dict(meta=dict(count=101),results=[dict(item,id='W100')])
        with tempfile.TemporaryDirectory() as path,patch.object(ca.time,'sleep'):
            folder=Path(path)
            for partial in (dict(final,meta=dict(count=102)),dict(final,results=[]),
                            dict(final,results=[dict(item,id='W9')]),
                            dict(final,results=[dict(item,id='W101',publication_date='2024-02-10')])):
                with patch('fetch.get',side_effect=[page,partial]),self.assertRaises(ValueError):
                    ca.fetch_year(folder,'core',2023)
                self.assertEqual(list(folder.iterdir()),[])
            with patch('fetch.get',side_effect=[page,final]) as request:
                ca.fetch_year(folder,'core',2023)
                ca.fetch_year(folder,'core',2023)
                self.assertEqual([args[0][1]['page'] for args in request.call_args_list],[1,2])
                self.assertFalse(any('cursor' in args[0][1] for args in request.call_args_list))
            self.assertEqual(read(folder/'2023.json.done')['query'],ca.oa_query(ids,2023))
        with patch('fetch.get',return_value=dict(meta=dict(count=10001),results=[])),patch.object(ca.time,'sleep'):
            with self.assertRaisesRegex(ValueError,'Split'):ca._pages({'S1':'A'},2023)

    def test_oa_id_date_issn_and_total(self):
        from collections import defaultdict,Counter
        dest=defaultdict(Counter);ids=ca.sources('core')
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'2024.json.gz'
            item=dict(id='W1',type='article',publication_date='2024-06-02',
                      primary_location=dict(source=dict(id='S36624081',issn=['0094-8276'])))
            def check(items,total=1):
                path.write_bytes(gzip.compress(pack(items).encode()))
                ca.seal(path,ids,2024,total)
                return ca.source_year(path,2024,dest,{'0094-8276':'0094-8276'},ids)
            self.assertEqual(check([item]),1)
            with self.assertRaises(ValueError):check([item],2)
            with self.assertRaises(ValueError):check([item,item],2)
            with self.assertRaises(ValueError):check([{**item,'publication_date':'2025-01-01'}])
            with self.assertRaises(ValueError):check([{**item,'primary_location':dict(source=dict(id='S36624081',issn=['0027-8424']))}])
            check([item])
            path.write_bytes(path.read_bytes()+b'!')
            with self.assertRaises(ValueError):ca.source_year(path,2024,dest,{},ids)

class ChinaIssues(unittest.TestCase):
    def card(self,key='castch',article='10.11947/j.AGCS.2026.20255001',ref='1309584675832692963'):
        title,slug,_=china.CAST[key]
        href=china.CAST_BASE+slug+'/CN/'+ref
        return f"""<ul class="article-list"><li><div class="article-l">
        <div class="j-title-1"><a href="{href}">多源观测反演断层同震滑动分布</a></div>
        <div class="j-author">李某，张某</div>
        <div class="j-volumn-doi">{title} . 2026, 55(10): 1711-1721. doi: {article}</div>
        <div class="j-abstract">{'大地测量观测约束同震位移和震后形变。'*8}</div>
        </div></li></ul>"""
    def test_publisher_metadata_not_article_identifiers_from_other_journals(self):
        body=self.card()
        first=china.toc(body,'castch')[0]
        self.assertEqual(first['id'],'10.11947/j.agcs.2026.20255001')
        self.assertEqual(first['authors'],['李某','张某'])
        self.assertIn('同震位移',first['_abstract'])
        self.assertEqual(first['date'],'2026')
        self.assertEqual(china.toc(self.card('castpg','10.6038/pg2026JJ0291'),'castpg')[0]['journal'],'地球物理学进展')
        for fake in [body.replace('joweb/chxb','joweb/other'),body.replace('castjournals.cast.org.cn','other.test'),
                     self.card(article='10.6038/pg2026JJ0291'),body.replace('2026,','2025,'),
                     body.replace('j-title-1','sidebar'),body+body.replace('断层','断裂带')]:
            with self.assertRaises(ValueError):china.toc(fake,'castch')
    def test_daily_retrieval_no_extra_article_requests(self):
        p=update.Probe('castch',{})
        with patch.object(update,'get',return_value=self.card())as get:update.journal(p,{})
        self.assertEqual(get.call_count,1)
        self.assertEqual((p.calls,p.total,len(p.rows)),(1,1,1))

    def test_submission_year_and_adjacent_volume(self):
        body=self.card('castdd','10.14075/j.jgg.2025.12.334')
        self.assertEqual(china.toc(body,'castdd')[0]['date'],'2026')
        for mismatch in ['2027','2001']:
            with self.assertRaises(ValueError):china.toc(body.replace('2025',mismatch),'castdd')
        with self.assertRaises(ValueError):china.cast_issue(china.soup(body),'castdd',(2026,55,11))
        prefix=china.CAST_BASE+'ddcl/CN/'
        def card(vol,site=prefix):
            return f'<div class="gk_qi" data-year="2026"><a href="{site}2026/55/{vol}">2026 Vol. 55 No. {vol}: 1-2</a></div>'
        archive=card(9)+card(10)+card(11,'https://wrong.test/')
        self.assertEqual(china.cast_archive(archive,'castdd')[0],((2026,55,10),prefix+'2026/55/10'))
        probe=update.Probe('castdd',{})
        with patch.object(update,'get',side_effect=[body,archive,body])as get,patch.object(update.time,'sleep'):
            update.journal(probe,{})
        self.assertEqual(get.call_args.args[0],prefix+'2026/55/10')
        self.assertEqual((probe.calls,probe.total,len(probe.rows)),(2,1,1))

class RegionalArchive(unittest.TestCase):
    row=dict(IssueID=25,IssueNum='01',PublishYear='2024',ArticleID=300,Title='玛多地震的震源破裂过程与同震形变',
             TitleE='Coseismic deformation of the Maduo earthquake',Publish_Date='2023-12-12',
             DOI='10.20015/j.cnki.ISSN1000-0666.2024.0001',Validity=True,PrePrint=False,
             AuthorsList='李乙<sup>1,2</sup>, 王丙<sup>3</sup>',Abstract_Chinese='利用大地测量与地震波反演破裂过程。'*9)
    def test_issue_reconciliation(self):
        issue=(25,'2024','01')
        v=dict(IsSuccess=True,Data=[self.row],ItemCount=1)
        p=dzyj.parse(v,issue)[0]
        self.assertEqual(p['date'],'2023-12-12')
        self.assertEqual(p['authors'],['李乙','王丙'])
        self.assertIs(p['publisherTitle'],True)
        self.assertTrue(p['translation'].startswith('Coseismic'))
        for bad in [dict(v,ItemCount=2),dict(v,Data=[self.row,self.row],ItemCount=2),dict(v,Data=[dict(self.row,IssueID=26)])]:
            with self.assertRaises(ValueError):dzyj.parse(bad,issue)
        for bad in [dict(self.row,DOI='10.1234/x'),dict(self.row,PrePrint=True),dict(self.row,Validity=False)]:
            self.assertIsNone(dzyj.article(bad))
    def test_persistent_id_and_conflicting_doi(self):
        record=dzyj.article(dict(self.row,DOI=''))
        self.assertEqual(record['id'],'dzyj-300')
        self.assertTrue(sr.tracked(record))
        self.assertFalse(sr.tracked(dict(record,url=dzyj.LINK+'301')))
        self.assertFalse(sr.tracked(dict(record,journal='地震')))
        counterpart=dzyj.article(self.row)
        pair=next(china.Families({p['id']:p for p in (record,counterpart)}).groups())
        self.assertEqual([p['id'] for p in pair],[counterpart['id'],record['id']])
        bad=dict(self.row,Publish_Date='2022-03-01',PublishYear='2022',DOI=next(iter(dzyj.SHARED)))
        self.assertEqual(dzyj.article(bad)['id'],'dzyj-300')
        self.assertEqual(dzyj.article(dict(bad,ArticleID=310))['id'],'dzyj-310')
    def test_rotating_issues_and_recovery(self):
        v=dict(IsSuccess=True,Data=dict(Field=[dict(ItemName=dzyj.NAME)],Year=[
            dict(PublishYear='2024',Issue=[dict(IssueId=i,IssueNum='0'+str(i),Count=99)for i in (1,2,3)])]))
        seen=[]
        def api(link,params=None,**kwargs):
            if link.endswith('GetCatalog'):return v
            i=params['IssueId'];seen.append(i)
            return dict(IsSuccess=True,ItemCount=1,Data=[dict(self.row,IssueID=i,IssueNum='0'+str(i))])
        p=update.Probe('dzyj')
        with patch.object(dzyj,'get',side_effect=api),patch.object(dzyj.time,'sleep'):
            dzyj.monitor(p,True);dzyj.monitor(p,True);dzyj.monitor(p,False)
        self.assertEqual(seen,[3,2,3,1,3])
    def test_research_scope(self):
        def reason(title,venue=dzyj.NAME):
            return sr.scope.reason(dict(title=title,journal=venue,kind='article'))
        for title in ['乡村聚落分布随地震的演变','地震震后应急避险安置点选址','地震后房屋人口分布研究','2025年缅甸7.9级地震供水系统震害调查与分析']:
            self.assertTrue(reason(title))
        self.assertFalse(reason('2021年云南漾濞MS6.4地震烈度与震害特征'))
        self.assertTrue(sr.qualifies(dict(id='10.1093/pnasnexus/pgag322',kind='article',journal='PNAS Nexus',
                 title='Edge seismic phase picking: Model distillation for multimodal early-warning systems')))
        self.assertFalse(sr.qualifies(dict(id='10.1073/pnas.0001112',kind='article',journal=sr.PNAS,
                 title='Emergency communications after earthquake reveal social network backbone of important ties')))
    def test_edition_bound_abstract_review(self):
        for key,row in sr.REVIEWED.items():
            p=dict(id=key,kind='article',journal=row['journal'],title=row['sourceTitle'],date=row['year'],abstractAvailable=True)
            self.assertTrue(sr.reviewed_subject(p))
            self.assertTrue(sr.qualifies(p))
            self.assertEqual(sr.candidate(p)['tags'],row['tags'])
            for change in [dict(id='10.1000/other'),dict(title='A different article'),dict(abstractAvailable=False),
                           dict(journal='Another title'),dict(revision=3),dict(events=[1]),dict(date='1981-01-01')]:
                self.assertFalse(sr.reviewed_subject(dict(p,**change)))
