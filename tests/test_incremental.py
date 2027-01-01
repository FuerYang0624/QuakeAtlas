"""End-to-end linking, preservation and safe fallback, without network calls."""
import sys,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from library import *
import apply_notes
from china import whu_details,publisher_details,toc
from versions import infer_links
from notes import reusable

def fixture(key,kind,title,event=2,authors=('A. Example','M Prober')):
    return dict(id=key,kind=kind,events=[event],proof=['test'],date='2026-02-07',added='2026-03-01',
        title=title,authors=list(authors),journal='Journal',sources=['Crossref'],tags=['source'],
        _abstract=' '.join('word'+str(i)for i in range(100)))

class ServerNotes(unittest.TestCase):
    def test_ask_only_for_missing_fields(self):
        from cloud_notes import task,validated
        p=dict(title='Testing the fault planes using geodetic observations')
        mode,msg,_=task(p,'')
        self.assertEqual(mode,'title')
        out=validated(p,mode,'通过大地测量观测检验断层面\nDo not save commentary.')
        self.assertEqual(out['translation'],'通过大地测量观测检验断层面')
        self.assertNotIn('zh',out)
        p['_abstract']='Two candidate fault models were tested by computing vertical displacements. Predictions vary in polarity at the station near the fault.'
        self.assertEqual(task(p,'')[0],'new')
        p.update(out)
        mode,msg,_=task(p,'')
        self.assertEqual(mode,'abstract')
        out=validated(p,mode,'<think>private</think>\n作者分别计算两个候选模型的地表位移。靠近断层的测站在两种模型下给出相反的垂向位移。\nTwo possible fault geometries predict opposite vertical motions at a station close to the rupture.')
        self.assertNotIn('translation',out)
        self.assertIn('zh',out)
        self.assertIn('en',out)
        p.pop('translation')
        p.update(out)
        mode,msg,_=task(p,'')
        self.assertEqual(mode,'title')
        self.assertNotIn('Two candidate',str(msg))
        self.assertFalse(validated(p,'title','2026年新地震的研究'))
        self.assertFalse(validated(p,'new','<think>不能显示的数据'))

class Future(unittest.TestCase):
    def test_new_locality_without_manual_edit(self):
        # No entry for this town in the manual list.
        pool=Pool()
        def register(day):
            pool.add('cenc',[dict(id='synthetic'+str(day),time=f'2023-06-{day:02} 06:38:00',magnitude=5.2,
              latitude=33.2,longitude=106.8,depth=13,location='甘肃省东溪源县')])
        register(4)
        events=pool.finish([])
        ix=Index(events)
        p=dict(title='2023年东溪源地震震源反演',date='2024-02-01')
        self.assertEqual(list(ix.assign(p)),[1])
        self.assertFalse(ix.assign(dict(p,date='2023-05-01')))
        register(7)
        ix=Index(pool.finish([]))
        self.assertFalse(ix.assign(p))
        dated=dict(p,title='2023年6月7日东溪源地震震源反演')
        self.assertEqual(list(ix.assign(dated)),[2])
    def test_tsunami_phrase(self):
        ev=Pool(jsonlines(DATA/'events.jsonl')).finish(cases())
        ix=Index(ev)
        p=dict(title='The Mw 7.5 Loyalty Islands earthquake and related tsunami of 5 December 2018',date='2021-11-16')
        self.assertEqual(list(ix.assign(p)),[1769])
        self.assertFalse(ix.assign(dict(p,title='A tsunami of tweets in Nepal in 2015')))
        self.assertEqual(list(ix.assign(dict(p,title='Deep-sea measurements of the 2004 Sumatra tsunami in 2011'))),
                         [ix.bykey['official20041226005853450_30']])
        self.assertEqual(list(ix.assign(dict(p,id='10.1007/s10950-011-9269-0'))),[155,156,157,158])
    def test_pacific_date_line(self):
        events={e['id']:e for e in jsonlines(DATA/'events.jsonl')}
        self.assertEqual(day_variants(events[2663]),['2023-05-10','2023-05-11'])
        self.assertEqual(day_variants(events[285]),['2011-03-11'])
    def test_method_and_acronyms(self):
        self.assertIn('GNSS',terms('高频GNSS同震观测'))
        self.assertIn('Back-projection',terms('P-wave backprojection'))
        self.assertIn('InSAR',terms('Coseismic motion from InSAR'))
        self.assertNotIn('InSAR',terms('Dynamics inferred from NISAR offsets'))
        self.assertNotIn('GPS',terms('CGPSLab'))
    def test_inland_earthquake(self):
        k='10.16256/j.issn.1001-8956.2025.03.003'
        issue=f"""<li class="noselectrow"><div class="j-title-1"><a href="/CN/{k}">阿图什两次地震的震源机制</a></div>
        <div class="j-author">甲, 乙</div><span class="j-volumn">内陆地震. 2025, 39(3)</span>
        <a class="j-doi">https://doi.org/{k}</a><p class="j-abstract">{'震源机制'*35}</p></li>"""
        item,=toc(issue,'nldz')
        self.assertEqual((item['id'],item['date'],item['authors']),(k,'2025',['甲','乙']))
        self.assertTrue(item['_abstract'])
        detail=f"""<meta name="citation_doi" content="{k}"><meta name="citation_online_date" content="2025/09/15">
        <p class="main_content_top_title">{item['title']}</p><p class="main_content_top_title">Two events in Artux</p>"""
        publisher_details(item,detail)
        self.assertEqual((item['date'],item['translation'],item['publisherTitle']),('2025-09-15','Two events in Artux',True))
        for bad in [issue.replace('/CN/','https://example.org/'),issue.replace('org/'+k,'org/'+k+'4'),issue.replace('2025,','2023,')]:
            with self.assertRaises(ValueError):toc(bad,'nldz')

    def test_journal_identifier(self):
        p={'id':'10.13203/example'}
        body='<meta name="dc.identifier" content="10.13203/EXAMPLE"><meta name="citation_online_date" content="2026-06-05"><meta name="citation_authors" content="甲名, 乙名，丙名，">'
        whu_details(p,body)
        self.assertEqual(p['authors'],['甲名','乙名','丙名'])
        self.assertEqual(p['date'],'2026-06-05')
        with self.assertRaises(ValueError):whu_details(dict(id='10.13203/new'),body)
    def test_wuhan_retries_only_missing_identifiers(self):
        import update
        key='10.13203/j.whugis20250215'
        page='https://ch.whu.edu.cn/article/doi/'+key
        item=dict(id=key,kind='article',journal=update.ISSUES['whu'][0],date='',basis='published',
                  title='2025年地震震源破裂与地震波形反演',url=page,sources=['期刊官网'])
        detail=f'<meta name="DC.Identifier" content="doi:{key}"><meta name="citation_online_date" content="2026/06/10">'
        bad=detail+'<meta name="citation_doi" content="10.13203/wrong">'
        previous={key:dict(item,abstractAvailable=True,date='2026-06-10',basis='online')}
        for known,first,status,n in [({},'<html></html>','ok',3),({},bad,'partial',2),(previous,None,'ok',1)]:
            p=update.Probe('whu')
            with patch('update.toc',return_value=[dict(item)]),patch('time.sleep'),patch(
                 'update.get',side_effect=['toc',first,detail]) as get:
                update.journal(p,known)
            self.assertEqual(get.call_count,n)
            self.assertEqual(p.status()['status'],status)
            if n==3:self.assertEqual(get.call_args.args[0],page)
            if status=='ok':self.assertEqual(p.rows[0]['date'],'2026-06-10')

    def test_publisher_titles_and_evidence(self):
        p={'id':'10.3969/example','title':'同震滑动分布及其反演'}
        body=('<meta name="citation_doi" content="10.3969/Example"><meta name="citation_publication_date" content="2025-05-18">'
              '<meta name="citation_online_date" content="2025-06-09"><meta name="citation_title" content="Coseismic slip distribution">'
              '<div id="collapseOne"><div class="panel-body"><p><strong>摘要：</strong>'+('计算地震引起的形变。'*15)+'</p><form>参考文献</form></div></div>')
        publisher_details(p,body)
        self.assertEqual(p['translation'],'Coseismic slip distribution')
        self.assertEqual(p['date'],'2025-05-18')
        self.assertNotIn('参考文献',p['_abstract'])
        self.assertNotIn('_abstract',public(p))
        self.assertTrue(p['publisherTitle'])
        with self.assertRaises(ValueError):publisher_details(dict(p,id='10.3969/another'),body)
    def test_years_and_length_units(self):
        self.assertEqual(YEAR.findall(fold('2026 M w 7.5 Off-Iwate')),['2026'])
        self.assertEqual(YEAR.findall('2026 M w 7.0 rupture at 2000 km'),['2026'])
        self.assertEqual(YEAR.findall('2025 M 8.8 mainshock 2010米'),['2025'])
        self.assertEqual(YEAR.findall('2024 m 6.8 mainshock 2000 m'),['2024'])
    def test_recent_feed_never_uses_a_backfill_date(self):
        from build import dated_science
        p=fixture('10.8888/a','article','A recent analysis')
        rows=[dict(p,date='2026-03-01',basis='registered'),dict(p,date='2026-03-01',basis='seen'),
              dict(p,date='2026-03'),p,dict(p,date='2026-03-02'),dict(p,date='2026-02-01',kind='data'),
              dict(p,date='2026-01-30'),dict(p,date='2026-01-31',kind='preprint')]
        self.assertEqual([v['date']for v in dated_science(rows,'2026-03-01')],['2026-02-07','2026-01-31'])
    def test_discovery_order(self):
        from build import change_order
        p=fixture('10.8888/a','article','Tsunami record')
        p.update(indexedAt='2026-03-01T00:00:00Z',basis='seen')
        r=dict(p,date='2026-03-02')
        self.assertEqual(merge(r,p)['date'],'2026-02-07')
        q=dict(p,id='10.8888/b',date='2022-01-01',indexedAt='2026-03-01T03:15:12Z')
        ordered=sorted(grouped({p['id']:p,q['id']:q}),key=change_order,reverse=True)
        self.assertEqual(ordered[0]['id'],q['id'])
        self.assertEqual(ordered[0]['changedAt'],q['indexedAt'])
        q.update(kind='preprint',related=[p['id']])
        groups=grouped({p['id']:p,q['id']:q})
        self.assertEqual(len(groups),1)
        self.assertEqual(groups[0]['changedAt'],q['indexedAt'])
    def test_more_precise(self):
        a=fixture('10.8888/sample','article','Rupture test')
        b=dict(a,date='2026',basis='published')
        self.assertEqual(merge(b,dict(a,basis='online'))['date'],'2026-02-07')

class Versions(unittest.TestCase):
    def test_complete_byline_identical_title_requires_unique_counterpart(self):
        title='Coseismic and transient deformation after the large 2020 earthquake in a subduction zone'
        earlier=fixture('10.8888/early','preprint',title,authors=['Ian Hamling','Sam Wright'])
        later=fixture('10.8888/later','article',title,authors=['Sam J. Wright','Ian J Hamling'])
        for p in (earlier,later):p.pop('_abstract',None)
        for bad in (dict(later,authors=['Sam Wright','I. Hamling']),dict(later,events=[7]),
                    dict(later,authors=['Jane Wright','Ian J Hamling']),dict(later,date='2018-01-01'),
                    dict(later,authorCount=10)):
            infer_links({p['id']:p for p in (earlier,bad)})
            self.assertNotIn('inferred',earlier)
        dup=dict(later,id='10.8888/other')
        infer_links({p['id']:p for p in (earlier,later,dup)})
        self.assertNotIn('inferred',earlier)
        pair={p['id']:p for p in (earlier,later)}
        infer_links(pair)
        self.assertEqual(earlier['inferred'],later['id'])
        self.assertEqual(len(grouped(pair)),1)
        self.assertEqual(set(pair),{'10.8888/early','10.8888/later'})

    def test_whitespace(self):
        a=fixture('10.8888/a','preprint','A source model from the 2025 M8.8 earthquake and tsunami')
        b=fixture('10.8888/b','article',a['title'].replace('M8','M 8'),authors=('Example, A','M Prober'))
        c=fixture('10.8888/c','data',a['title'])
        self.assertEqual(len(grouped({x['id']:x for x in [a,b,c]})),2)
    def test_cross_archive_name_variants(self):
        title='Near-field characterization and stress transfer in the 2026 Sanliurfa earthquake'
        a=fixture('10.8888/early','preprint',title,authors=['Pat Example'])
        b=fixture('10.8888/later','preprint',title.replace('characterization','constraints'),authors=['Pat J. Example'])
        b['date']='2026-02-17'
        records={a['id']:a}
        infer_links(records)
        self.assertIn('textKey',a)
        a.pop('_abstract')
        for bad in (dict(b,authors=['Pam Example']),dict(b,events=[42]),dict(b,_abstract='Other. '+b['_abstract']),dict(b,kind='data')):
            cases={a['id']:dict(a),bad['id']:bad}
            infer_links(cases)
            self.assertEqual(len(grouped(cases)),2)
        records[b['id']]=b
        infer_links(records)
        self.assertEqual(a.get('inferred'),b['id'])
        combined=grouped(records)
        self.assertEqual(len(combined),1)
        self.assertNotIn('textKey',combined[0])
        self.assertEqual(combined[0]['versions'][0]['id'],a['id'])

    def test_unique_high_confidence_match(self):
        a=fixture('10.8888/a','preprint','A model of the 2026 earthquake from tsunami waveforms')
        b=fixture('10.8888/b','article','The 2026 earthquake model from tsunami waveforms')
        for bogus in (dict(b,events=[3]),dict(b,authors=['B. Else']),dict(b,_abstract='Numbers only.')):
            records={x['id']:x for x in [a,bogus]}
            infer_links(records)
            self.assertEqual(len(grouped(records)),2)
        c=dict(b,id='10.8888/c')
        records={x['id']:x for x in [a,b,c]}
        infer_links(records)
        self.assertNotIn('inferred',a)
        del records[c['id']]
        infer_links(records)
        merged=grouped(records)
        self.assertEqual(len(merged),1)
        self.assertEqual(merged[0]['id'],b['id'])
        self.assertEqual(merged[0]['versions'][0]['id'],a['id'])
        self.assertEqual(merged[0]['versions'][0]['inferred'],b['id'])

class Recovery(unittest.TestCase):
    def test_recent_event_backcheck(self):
        import update,sweeps
        t=asdate('2026-12-29T05:11:02Z')
        event=next(p for p in jsonlines(DATA/'events.jsonl')if p['id']==3417)
        event['t']=iso(t-timedelta(hours=2))
        ix=Index([event])
        jobs,targets=sweeps.planned([event],ix,{},t)
        self.assertEqual(len(jobs),1)
        self.assertTrue('Huining' in jobs[0][0] or '会宁'in jobs[0][0])
        history={}
        sweeps.stamp_success(history,targets,[],t)
        self.assertFalse(history)
        probes={k:update.Probe(k)for k in ('earth','cr','rotate')}
        probes['cr'].calls=1
        with patch('update.get',return_value={'message':{'total-results':0,'items':[]}})as request,patch('time.sleep'):
            history=update.catch_up_events([event],probes,{}, {},t)
            request.assert_called_once()
        self.assertEqual(history['3417']['query'],jobs[0][0])
        self.assertEqual(history['3417']['round'],1)
        self.assertFalse(sweeps.planned([event],ix,history,t+timedelta(hours=2))[0])
        next_query=sweeps.planned([event],ix,history,t+timedelta(days=1))[0]
        self.assertTrue(next_query)
        self.assertNotEqual(jobs[0],next_query[0])
        self.assertFalse(sweeps.planned([event],ix,history,t+timedelta(days=160))[0])
        probes['rotate']=update.Probe('rotate')
        probes['cr'].problems=['HTTP 429']
        with patch('update.get')as request:
            self.assertEqual(update.catch_up_events([event],probes,{}, {},t),{})
            request.assert_not_called()

    def test_target_coverage_is_response_based(self):
        import sweeps
        history={}
        now=asdate('2026-12-29T03:11:20Z')
        sweeps.stamp_success(history,{'same query':{2609,2612},'timed out':{277}},['same query'],now)
        self.assertEqual(set(history),{'2609','2612'})
        self.assertEqual(history['2612']['checked'],'2026-12-29T03:11:20Z')

    def test_proceedings_periodicals_do_not_disappear_from_journals(self):
        from metadata import crossref, openalex, PNAS
        row={'DOI':'10.1073/pnas.1212790110','title':['Compressive sensing of frequency-dependent seismic radiation from subduction zone megathrust ruptures'],
             'type':'journal-article','published':{'date-parts':[[2013,3,19]]}}
        oa={'type':'article','doi':row['DOI'],'title':row['title'][0],'publication_date':'2013-03-19'}
        def articles(name):
            cr=crossref(dict(row,**{'container-title':[name]}))
            source={'display_name':name,'type':'journal'}
            ax=openalex(dict(oa,primary_location={'source':source}))
            return cr,ax
        for name in (PNAS,PNAS+' of the United States of America','Proc. Natl. Acad. Sci. U.S.A.','PNAS'):
            for p in articles(name):
                self.assertEqual((p['kind'],p['journal']),('article',PNAS))
        for name in ('PNAS Nexus','Proceedings of the Japan Academy, Series B',
                     "Proceedings of the Geologists’ Association",'Proceedings of the IEEE'):
            self.assertTrue(all(p['kind']=='article' and p['journal']!=PNAS for p in articles(name)))
        for name in ('Coastal Engineering Proceedings','AIP Conference Proceedings',
                     'Proceedings of the National Academy of Sciences workshop','Proceedings of ICES'):
            self.assertTrue(all(p['kind']=='conference' for p in articles(name)))
        source={'display_name':PNAS,'type':'conference'}
        self.assertEqual(openalex(dict(oa,primary_location={'source':source}))['kind'],'conference')
        self.assertEqual(crossref(dict(row,type='proceedings-article',**{'container-title':[PNAS]}))['kind'],'conference')

    def test_journal_browse_has_no_title_condition(self):
        import update
        p=update.Probe('venues')
        live=list(update.journal_queries(p))
        queries=list(update.journal_queries(p,True))
        ordinary=len(update.JOURNAL_ROWS)-1  # Scientific Reports has its own batch.
        self.assertEqual(ordinary,89)
        labels=['GRL · EPSL · PNAS',*(f'ISSN {s+1}–{min(s+20,ordinary)}' for s in range(0,ordinary,20)),
                'Scientific Reports']
        self.assertEqual((len(live),len(queries)),(len(labels),2*len(labels)))
        self.assertTrue(all('type:journal-article' in r['filters'] for r in queries))
        self.assertEqual(len([r for r in queries if 'from-update-date:' in r['filters']]),len(labels))
        for key in ('0037-1106','1001-8956','0949-7714','1793-4311','2169-9011','1558-0644','1616-7341'):
            self.assertEqual(sum('issn:'+key in step['filters'] for step in live[1:-1]),1,key)
        for serial in ('0027-8424','1091-6490','0012-821X','1385-013X','0094-8276','1944-8007'):
            self.assertIn('issn:'+serial,live[0]['filters'])
            self.assertEqual(sum('issn:'+serial in step['filters'] for step in live),1)
            self.assertEqual(sum('issn:'+serial in step['filters'] for step in queries),2)
        with patch.object(update,'JOURNAL_ROWS',update.JOURNAL_ROWS[:1]*2):
            with self.assertRaisesRegex(ValueError,'Duplicate ISSN'):list(update.journal_queries(p))
        result={'message':{'total-results':0,'items':[]}}
        with patch('update.get',return_value=result)as net,patch('time.sleep'):
            for spec in live:update.cross(p,**spec)
            for call in net.call_args_list:
                self.assertNotIn('query.title',call.args[1])
        self.assertEqual(p.status()['queries'],labels)
        issued=[v[5:]for q in live for v in q['filters'].split(',') if v.startswith('issn:')]
        self.assertEqual(sorted(issued),sorted(k for row in update.JOURNAL_ROWS for k in row.split('\t')[1].split()))
        self.assertEqual(len(issued),154)
        self.assertEqual(len(issued),len(set(issued)))
        for attr in ('from-update-date:', 'from-created-date:'):
            self.assertEqual(sorted(issued),sorted(v[5:] for q in queries if attr in q['filters']
                                                   for v in q['filters'].split(',') if v.startswith('issn:')))
        import catalogue_audit
        archived={key for name,ids in catalogue_audit.registry().values() for key in ids}
        self.assertGreaterEqual(len(archived),452)
        self.assertLess(set(issued),archived)
        for serial in ('1873-1201','2576-604X','2948-2100','2959-8753','2096-5990','2169-8996','0098-3004'):
            self.assertIn(serial,archived)
        for state in ('failed','partial','ok'):
            probe=update.Probe('venues',{'priority':{'changes':{'status':state}}})
            revisions=[q for q in update.journal_queries(probe) if 'from-update-date:' in q['filters']]
            self.assertEqual([q['label'] for q in revisions],[] if state=='ok' else ['GRL · EPSL · PNAS Δ'])
        self.assertIn('issn:2045-2322,type:',live[-1]['filters'])

    def test_short_crossref_page(self):
        from update import Probe,cross
        pages=[{'message':{'total-results':2,'items':[dict(DOI='10.8888/a')],'next-cursor':'x'}},
               {'message':{'total-results':2,'items':[dict(DOI='10.8888/b')]}}]
        p=Probe('cr')
        with patch('update.get',side_effect=pages),patch('time.sleep'):
            cross(p,'earthquake',rows=5)
        self.assertEqual(p.total,2)
        self.assertEqual(p.status()['status'],'ok')
        fail=Probe('cr')
        with patch('update.get',side_effect=[pages[0],pages[0]]),patch('time.sleep'):
            cross(fail,'earthquake',rows=5)
        self.assertEqual(fail.status()['status'],'partial')
    def test_stalled_cursor_confirmation(self):
        from update import Probe,cross
        short={'message':{'total-results':2,'items':[dict(DOI='10.8888/a')],'next-cursor':'x'}}
        good={'message':{'total-results':2,'items':[dict(DOI='10.8888/a'),dict(DOI='10.8888/b')]}}
        for response,result in ((good,'ok'),(short,'partial')):
            p=Probe('cr')
            with patch('update.get',side_effect=[short,short,response])as net,patch('time.sleep'):
                cross(p,'earthquake',filters='from-created-date:2026-11-11',rows=5,depth=4)
            self.assertEqual(p.status()['status'],result)
            self.assertNotIn('cursor',net.call_args.args[1])
            self.assertEqual(net.call_count,3)

    def test_byline_keeps_teams(self):
        from metadata import byline
        p=dict(authors=['Ada Wang','Geodesy Research Group, Yale University','Graduate School of Science, Example University, Tokyo','Bob Chen'],
               kind='article',sources=['Crossref'])
        clean=byline(p)
        self.assertEqual(clean['authors'],[p['authors'][i]for i in [0,1,3]])
        self.assertEqual(clean['organizations'],[p['authors'][2]])
        self.assertEqual(byline(clean),clean)
        group=dict(p,authors=['University of Maryland, College Park','Institute of Geophysics, Beijing'])
        self.assertEqual(byline(group),group)
        self.assertEqual(byline(dict(p,kind='report'))['authors'],p['authors'])

    def test_topic_window_and_notice_propagation(self):
        import update
        probe=update.Probe('thematic')
        record={'doi':'10.1234/xyz','is_retracted':True}
        with patch('topics.fetch_page',return_value={'results':[record],'meta':{'count':1}})as request,patch('time.sleep'):
            update.thematic_issues(probe)
        self.assertEqual(probe.notices,{'10.1234/xyz':{'source':'OpenAlex'}})
        self.assertEqual(probe.rows,[])
        self.assertIn('primary_topic.id:T10110|T14146',request.call_args.args[0])
        self.assertIn('type:article|preprint',request.call_args.args[0])
        self.assertNotIn('primary_location.source',request.call_args.args[0])
    def test_rate_limit_does_not_repeat(self):
        import update
        tasks={k:update.Probe(k)for k in ('oa','core','domestic','thematic')}
        with patch('update.get',side_effect=RateLimited('slow down'))as request:
            update.oa_stream(tasks,True,0)
        self.assertEqual(request.call_count,1)
        for p in tasks.values():self.assertIn('HTTP 429',p.problems)
    def test_shared_quota_rotates_without_retrying(self):
        import update
        first='oa'
        for expected in ['oa','core','domestic','thematic','oa']:
            tasks={k:update.Probe(k,{'checked':'2025-01-01T00:00:00Z','success':'2024-12-31T23:00:00Z'})
                   for k in ('oa','core','domestic','thematic')}
            called=[]
            def limited(reader,probe,*args):
                called.append(probe.key);probe.issue('HTTP 429')
            with patch('update.safely',side_effect=limited):
                first=update.oa_stream(tasks,False,0,first)
            self.assertEqual(called,[expected])
            for k,p in tasks.items():
                status=p.status()
                self.assertEqual(status['success'],'2024-12-31T23:00:00Z')
                self.assertEqual(status['status'],'failed' if k==expected else 'deferred')
                if k!=expected:self.assertEqual(status['checked'],'2025-01-01T00:00:00Z')
        with patch('update.safely') as invoke:
            self.assertEqual(update.oa_stream({k:update.Probe(k) for k in tasks},False,0,'core'),'oa')
            self.assertEqual(invoke.call_count,4)
    def test_wall_clock(self):
        import fetch,threading,time
        stop=threading.Event()
        with patch('fetch._transfer',side_effect=lambda *a:stop.wait(8)):
            start=time.monotonic()
            try:
                with self.assertRaises(TimeoutError):fetch.get(fetch.CENC,timeout=.08,attempts=1)
                self.assertLess(time.monotonic()-start,2)
            finally:stop.set()
    def test_nedc_supplements_ceic(self):
        import update
        source=dict(id='NE.20230102163500',time='2023-01-02 16:35:00',magnitude=4.7,
           latitude=35.,longitude=105.,depth=12,location='甘肃省东溪源县',domestic=True)
        p=update.Probe('nedc')
        with patch('bulletin.fetch_page',return_value=([source],1,1)):
            update.bulletin_cn(p)
        pool=Pool()
        pool.add('cenc',p.rows)
        self.assertEqual(len(pool.finish([])),1)
        pool.add('cenc',[dict(source,id='CC.example',magnitude=4.8)])
        pool.add('cenc',p.rows)
        ev=pool.finish([])
        self.assertEqual(len(ev),1)
        self.assertEqual(ev[0]['solutions']['cenc']['id'],'CC.example')
        self.assertEqual(ev[0]['m'],4.8)
    def test_partial_ai_failure(self):
        p=fixture('10.8888/a','article','Measurements of the earthquake by GPS')
        metadata={p['id']:public(p)}
        state={}
        with tempfile.TemporaryDirectory()as d,ExitStack()as stack:
            for k in ('TODO','DONE'):stack.enter_context(patch.object(apply_notes,k,Path(d)/k))
            todo=apply_notes.stage({p['id']:p},[p['id']],state,10)
            self.assertEqual(len(todo),1)
            apply_notes.integrate(metadata,state,todo,{})
            self.assertEqual(metadata[p['id']]['title'],p['title'])
            self.assertEqual(state['pending'],{p['id']:0})
            self.assertEqual(state['ai']['state'],'skipped')
            apply_notes.integrate(metadata,state,todo,{apply_notes.note_key(p):{'translation':'利用GPS观测地震'}})
            self.assertEqual(metadata[p['id']]['translation'],'利用 GPS 观测地震')
            self.assertNotIn('_abstract',metadata[p['id']])
            self.assertEqual(state['pending'],{})
    def test_historical_magnitude_is_not_the_subject(self):
        from notes import audit_public_note,consistent_subject,translated_title,typeset
        title='2016 Ecuador earthquake (Mw 7.8) from tsunami data'
        p={'title':title,'_abstract':'The Mw 7.8 event in 2016 followed an Mw 8.2 event in 1979. '*4}
        n={'translation':'2016 年厄瓜多尔 Mw 7.8 地震海啸研究','zh':'2016 年发生了 Mw 8.2 地震。','en':'The 2016 event had Mw 8.2.','model':'Qwen3-4B'}
        self.assertNotIn('zh',reusable(n,p))
        self.assertIn('translation',reusable(n,p))
        old=dict(n,title=title)
        audit_public_note(old)
        self.assertNotIn('en',old)
        self.assertFalse(translated_title('2016年厄瓜多尔地震',title))
        self.assertFalse(translated_title('2016 年厄瓜多尔 Ms 7.8 地震海啸研究',title))
        self.assertFalse(translated_title('2016 年厄瓜多尔 Mw 7.8 地震海啸研究',title.replace('Mw','M')))
        self.assertFalse(consistent_subject(title,'地震的震级是 ML 7.8。'))
        self.assertTrue(consistent_subject(title,'地震的震级是 Mw 7.8。'))
        self.assertTrue(consistent_subject('M 7.8 earthquake','地震的震级是 Mw 7.8。','We studied the Mw 7.8 earthquake.'))
        self.assertFalse(consistent_subject('M 7.8 earthquake','地震的震级是 Mw 7.8。','We studied the Ms 7.8 earthquake.'))
        self.assertTrue(consistent_subject(title,'The modeled slip was 8.2 m.'))
        self.assertFalse(consistent_subject('Ecuador earthquakes','Mw 7.8 event',p['_abstract']))
        self.assertFalse(consistent_subject(title,'2016 年的 8.2 级地震'))
        self.assertEqual(typeset('南沙群岛地震','South Sandwich Islands earthquake'),'南桑威奇群岛地震')
        self.assertEqual(typeset('南沙群岛','Spratly Islands earthquake'),'南沙群岛')
        self.assertEqual(typeset('厄瓜多尔16日4月2016年Mw7.8地震'),'厄瓜多尔 2016 年 4 月 16 日 Mw 7.8 地震')
    def test_unfounded(self):
        p={'title':'Slip from ground observations','_abstract':'The geodetic observations favor a shallow slip model. '*3}
        for title in ('利用SWOT的同震位移','首次测量某地震','2026年地面位移'):
            self.assertFalse(reusable({'translation':title},p))
        self.assertNotIn('zh',reusable({'zh':'采用GNSS的震源模型','en':'The source model uses GNSS.'},p))
if __name__=='__main__':unittest.main()
