"""Link retitled preprints conservatively without discarding any identifier."""
from collections import defaultdict
import hashlib
import unicodedata
import re
from difflib import SequenceMatcher
from metadata import Families,fold

def author(name):
    return tuple(sorted(fold(name).split()))

def match(a,b):
    if len(a['title'])<32 or len(b['title'])<32:return False
    if not set(a['events']).intersection(b['events']):return False
    if not a['authors'] or not b['authors'] or author(a['authors'][0])!=author(b['authors'][0]):return False
    names=[{author(x) for x in p['authors'] if author(x)} for p in (a,b)]
    if not all(names) or len(names[0]&names[1])/len(names[0]|names[1])<.6:return False
    abstracts=[fold(p.get('_abstract',''))[:2600].split() for p in (a,b)]
    if any(len(z)<40 for z in abstracts):return False
    g,h=[set(zip(z,z[1:],z[2:])) for z in abstracts]
    if min(len(g),len(h))<35:return False
    shared=len(g&h)/min(len(g),len(h))
    if shared<.38:return False
    left,right=[fold(p['title']).split() for p in (a,b)]
    jaccard=len(set(left)&set(right))/max(1,len(set(left)|set(right)))
    sim=SequenceMatcher(None,''.join(left),''.join(right),autojunk=False).ratio()
    return (shared>=.60 and (sim>=.60 or jaccard>=.50)) or (sim>=.78 and jaccard>=.44)

def text_token(p):
    """Compare two abstracts without placing the text in public data."""
    if '_abstract' not in p:
        return p.get('textKey','') if p.get('kind')=='preprint' else ''
    s=unicodedata.normalize('NFKC',p['_abstract']).casefold()
    s=re.sub(r'^abstract\b[.:\s]*','',s.strip())
    s=' '.join(s.split())
    if len(s)<500 or len(set(s.split()))<48:return ''
    return hashlib.sha256(s.encode()).hexdigest()

def equivalent_name(a,b,solo):
    x,y=fold(a).split(),fold(b).split()
    if not x or not y:return False
    if sorted(x)==sorted(y):return True
    if min(len(x),len(y))<2 or x[-1]!=y[-1] or len(x[-1])<2:return False
    if x[0]==y[0] and len(x[0])>=2 and len(set(x)&set(y))>=2:return True
    return not solo and len(x[-1])>=4 and x[0][0]==y[0][0] and min(len(x[0]),len(y[0]))==1

def same_text_pair(a,b):
    """The same editorial summary can describe several unrelated papers."""
    if not set(a.get('events',())).intersection(b.get('events',())):return False
    if abs(int(a['date'][:4])-int(b['date'][:4]))>4:return False
    if not a['authors'] or len(a['authors'])!=len(b['authors']):return False
    if not all(equivalent_name(x,y,len(a['authors'])==1) for x,y in zip(a['authors'],b['authors'])):return False
    t,u=fold(a['title']),fold(b['title'])
    if min(len(t),len(u))<30:return False
    words=lambda s:{x for x in s.split() if len(x)>3 and x not in ('study','analysis','using','earthquake','earthquakes','earth','from','with','data','based','seismic','tsunami')}
    return (len(words(t)&words(u))>=3 or SequenceMatcher(None,t,u,autojunk=False).ratio()>=.76)

def exact_preprints(works):
    groups=defaultdict(list)
    families=Families(works)
    for p in works.values():
        if p['kind']not in ('article','preprint'):continue
        key=text_token(p)
        if p['kind']=='preprint':
            if key:p['textKey']=key
            elif '_abstract'in p:p.pop('textKey',None)
        if key:groups[key].append(p)
    for matches in groups.values():
        unique={}
        for p in matches:
            node=families.find(p['id'])
            if node not in unique or unique[node]['kind']=='preprint'and p['kind']=='article':
                unique[node]=p
        if len(unique)!=2:continue
        source,target=sorted(unique.values(),key=lambda p:(p['kind']=='article',p['date'],p['id']))
        if source['kind']!='preprint' or source.get('inferred'):continue
        if any(works.get(k,{}).get('kind')=='article'for k in source.get('related',())):continue
        if target['kind']=='preprint' and target.get('inferred'):continue
        if same_text_pair(source,target):
            source['inferred']=target['id']

def same_byline(a,b):
    """Match a complete multi-author list with omitted middle names.
    Two full names are required. A shared surname and a first initial do not suffice.
    """
    left,right=a['authors'],b['authors']
    if len(left)<2 or len(left)!=len(right):return False
    if any(p.get('authorCount',len(left))!=len(left) for p in (a,b)):return False
    def signature(names):
        result=[]
        for name in names:
            words=fold(name).split()
            if len(words)<2 or min(len(words[0]),len(words[-1]))<2:return []
            result.append((words[0],words[-1],tuple(word[0] for word in words[1:-1])))
        return result
    x,y=signature(left),signature(right)
    if not x or not y or len({r[:2] for r in x})!=len(x):return False
    # Author order can be corrected between the submission and the article.
    return all(u[:2]==v[:2] and (not u[2] or not v[2] or u[2]==v[2])
               for u,v in zip(sorted(x),sorted(y)))

def matching_titles(works):
    targets=defaultdict(list)
    candidates=[]
    for group in Families(works).groups():
        p=group[0]
        if p['kind'] not in ('article','preprint') or not p.get('authors'):continue
        title=fold(p['title'])
        if len(title)<55 or len(title.split())<8:continue
        if p['kind']=='article':
            targets[title].append(p)
        elif not any(q.get('inferred') for q in group):
            candidates.append((title,p))
    for title,p in candidates:
        # Do not resolve an ambiguous title by comparing names alone.
        if len(targets[title])!=1:continue
        q=targets[title][0]
        if (set(p.get('events',())).intersection(q.get('events',())) and
                abs(int(p['date'][:4])-int(q['date'][:4]))<=4 and same_byline(p,q)):
            p['inferred']=q['id']

def infer_links(works):
    """Retain high-confidence connections across jobs. Only consider a unique target.
    Explicit publisher links take precedence. Abstracts never leave the build runner.
    """
    for p in works.values():
        if p.get('inferred') and any(works.get(k,{}).get('kind')=='article' for k in p.get('related',[])):
            p.pop('inferred',None)
    exact_preprints(works)
    matching_titles(works)
    groups=list(Families(works).groups())
    by_author=defaultdict(list)
    for family in groups:
        target=family[0]
        if target['kind']=='article' and target.get('authors') and target.get('_abstract'):
            by_author[author(target['authors'][0])].append(target)
    for family in groups:
        candidate=family[0]
        if candidate['kind']!='preprint' or not candidate.get('authors') or not candidate.get('_abstract'):continue
        matches=[p for p in by_author[author(candidate['authors'][0])] if match(candidate,p)]
        if len(matches)==1:candidate['inferred']=matches[0]['id']
