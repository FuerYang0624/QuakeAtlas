"""Link retitled preprints conservatively without discarding any identifier."""
from collections import defaultdict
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

def infer_links(works):
    """Retain high-confidence connections across jobs. Only consider a unique target.
    Explicit publisher links take precedence. Abstracts never leave the build runner.
    """
    for p in works.values():
        if p.get('inferred') and any(works.get(k,{}).get('kind')=='article' for k in p.get('related',[])):
            p.pop('inferred',None)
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
