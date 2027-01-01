"""Fast, local plausibility checks shared by new answers and stored translations.

No network or inference. Prefer the original citation to a guessed translation.
A bilingual gloss is only a way to translate a name already present in a title.
"""
from __future__ import annotations

from functools import lru_cache
import re
import unicodedata

AUTO = ('Qwen', 'DeepSeek')
# Restrict geographic additions, not transliteration choices. Give islands
# and ranges distinct identities even when they are neighbouring source zones.
REGIONS = [
    ('北海道',r'\bh\s*okkaid[oō]|hokkaid[oō]|北海道|хоккайдо|\biburi\b|胆振'),
    ('千岛|千島|库里尔',r'kuril|kurile|chishima|千岛|千島|куриль'),
    ('西伯利亚|西伯利亞',r'sib[eé]ri|sibir|сибир|西伯利'),
    ('乌拉尔|烏拉爾',r'\bural(?:s|ia\w*)?\b|урал|乌拉尔|烏拉爾'),
    ('库页岛|萨哈林|樺太',r'sakhalin|sahalin|karafuto|сахалин|库页岛|萨哈林|樺太'),
    ('土耳其',r'turkey|türki|turki|tuerki|土耳其'),
    ('蒙古国',r'mongolia|蒙古国'),
    ('克什米尔',r'kashmir|克什米尔'),
    ('加利福尼亚',r'california|\bcalif\b|加利福尼亚'),
    ('新西兰',r'new zealand|aotearoa|\bnz\b|新西兰'),
    ('西藏',r'\btibet|xizang|西藏|青藏'),
    ('墨西哥',r'm[eé]xic|墨西哥'),
    ('尼泊尔',r'nepal|尼泊尔'),
    ('委[内內]瑞拉',r'venezuela|委内瑞拉'),
    ('堪察加|勘察加',r'kamchat|камчат|堪察加|勘察加'),
    ('安纳托利亚',r'anatoli|anadolu|安纳托利亚'),
    ('巴青',r'ba[ -]?q[ieê]n|bachen|巴青'),
    ('会宁',r'hui[ -]?ning|会宁'),
    ('汶川',r'wen[ -]?chuan|汶川'),
    ('鲁甸',r'lu[ -]?dian|鲁甸'),
    ('泸定',r'lu[ -]?ding|泸定'),
    ('熊本',r'kumamoto|熊本'),
    ('缅甸|緬甸',r'myanmar|burm|缅甸|緬甸'),
    ('苏门答腊|苏门达腊',r'sumatr|sumater|苏门答腊|苏门达腊'),
]
FAST = re.compile('|'.join(v for v,_ in REGIONS))
NEIGHBOURS = re.compile('|'.join(v for v,_ in REGIONS[:5]))
DEST = re.compile('|'.join(f'(?P<g{i}>{v})' for i,(v,_) in enumerate(REGIONS)))
ORIG = [re.compile(v,re.I) for _,v in REGIONS]
REPEAT = re.compile(r'([\u3400-\u9fff]{3,12})(?:[\s，。、\-—]*\1){2,}')
ENGLISH = re.compile('[A-Za-z]{3}')
CJK = re.compile('[\u3400-\u9fff]')
CONFLICT = (
    (r'sakhalin',r'千岛(?:群岛)?(?:中央断层|地震|的?震源| \d+ 月)|千島地震'),
    (r'hokkaid[oō]',r'千岛(?:群岛)?(?:北部)?(?:的)?(?:地震|震群)'),
    (r'katav.ivanovsk|sikhote.alin|ke(?:ping|pin)tage|wudalianchi|yutian|baikal',r'西伯利亚(?:[-—]阿林|[柯凯]坪?平?塔格|卡塔夫|裂谷|于田|五大连池)'),
    (r'\bt[oō]hoku',r'北海道大地震'),
    (r'\bkuril',r'库页岛(?:弧|俯冲带|地震|强震|海沟|[-—]堪察加)|萨哈林岛(?:海沟|俯冲带|地震|强震)|库页[-—]堪察加'),
    (r'\bhuining\b',r'巴青地震'),
    (r'\bbaqing\b',r'会宁地震'),
)
CONFLICT = tuple((re.compile(a,re.I),re.compile(b)) for a,b in CONFLICT)
REQUIRED = tuple((re.compile(k,re.I),re.compile(v,re.I)) for k,v in (
    (r'\bh\s*okkaid[oō]\b',r'北海道|hokkaid[oō]'),
    (r'\bkuril(?:e|es|s)?\b',r'千[岛島]|库里尔|kuril'),
    (r'\bsakhalin\b',r'萨哈林|库页|樺太|sakhalin'),
    (r'\bhuining\b',r'会宁|huining'),
    (r'\bbaqing\b',r'巴青|baqing'),
))
CLUES = (
    (r'\bnorthern hokkaido\b','Northern Hokkaido=北海道北部'),
    (r'\bhokkaid[oō]\b','Hokkaido=北海道'),
    (r'\bsakhalin\b','Sakhalin=萨哈林岛'),
    (r'\bkurils?\b','Kuril Islands=千岛群岛'),
    (r'\burals?\b','Urals=乌拉尔'),
    (r'\btransbaikal','Transbaikalia=外贝加尔'),
    (r'\bsikhote[ -]alin','Sikhote-Alin=锡霍特山脉'),
    (r'\byutian\b','Yutian=于田'),
    (r'\bkepingtage\b','Kepingtage=柯坪塔格'),
    (r'\bcore.mantle boundary','core-mantle boundary=核幔边界'),
    (r'\bgeothermal','geothermal=地热'),
    (r'\bseismic swarm','seismic swarm=震群'),
)
CLUES = tuple((re.compile(k,re.I),v)for k,v in CLUES)


def glossary(title):
    return [v for k,v in CLUES if k.search(title)]


def extra_place(original, translation, *, strict=True):
    if not (FAST if strict else NEIGHBOURS).search(translation):
        return False
    for found in DEST.finditer(translation):
        i = int(found.lastgroup[1:])
        if (strict or i < 5) and not ORIG[i].search(original):
            return True
    return False


@lru_cache(maxsize=81920)
def title_problem(title, translation, *, strict=False):
    if not translation:
        return ''
    if REPEAT.search(translation):
        return 'repetition'
    # Be conservative on legacy translations. A broader country name may
    # be a valid clarification (e.g. Kaikoura, New Zealand). Fresh answers
    # must stay as specific as the supplied original.
    if ENGLISH.search(title) and not CJK.search(title) and CJK.search(translation):
        original = unicodedata.normalize('NFKC',title)
        if extra_place(original,translation,strict=strict):
            return 'place'
        if strict:
            for origin, target in REQUIRED:
                if origin.search(original) and not target.search(translation):
                    return 'missing-place'
    return ''


@lru_cache(maxsize=49152)
def guide_problem(title, zh, en, abstract=''):
    if bool(zh) != bool(en):
        return 'missing-language'
    if not zh:
        return ''
    if REPEAT.search(zh):
        return 'repetition'
    if not FAST.search(zh):
        return ''
    # Full evidence for new answers. In archives lacking raw abstracts avoid
    # intruding on descriptions of a different station, region or comparison.
    if abstract:
        if extra_place(title+' '+abstract,zh):
            return 'place'
    elif any(b.search(zh) and a.search(title) for a,b in CONFLICT) and extra_place(title+' '+en,zh):
        return 'place-conflict'
    return ''


@lru_cache(maxsize=131072)
def compact(text):
    # Use a comparison key only. Do not collapse spelling in the original.
    s=re.sub(r'[\W_]+','',unicodedata.normalize('NFKC',text).casefold())
    return s.replace('活动变形','活动形变').replace('地壳变形','地壳形变')


def restates(title, translation, zh, en):
    if not zh or not en:
        return ''
    refs={compact(t) for t in (title,translation) if t}
    if compact(zh) in refs:
        return 'zh'
    if compact(en) in refs:
        return 'en'
    return ''


def screen(p, reviewed=None):
    """Remove only a flagged generated field. Never alter original evidence."""
    if not p.get('model','').startswith(AUTO):
        return ()
    issues=[]
    copied = restates(p['title'],p.get('translation',''),p.get('zh',''),p.get('en',''))
    if (not p.get('publisherTitle') and p.get('translation') and
            not (reviewed and reviewed.get('sourceTitle') == p['title'] and
                 reviewed.get('sourceRevision',0) == p.get('revision',0) and
                 reviewed.get('translation') == p['translation'])):
        reason=title_problem(p['title'],p['translation'])
        if reason:
            issues.append('title-'+reason)
            p.pop('translation',None)
    reason=guide_problem(p['title'],p.get('zh',''),p.get('en',''),p.get('_abstract',''))
    # A title posing as a Chinese note is not an abstract. When an old
    # English note alone is a copy, preserve the useful Chinese explanation.
    if not reason and copied == 'zh':
        reason = 'restatement'
    if reason:
        issues.append('guide-'+reason)
        p.pop('zh',None)
        p.pop('en',None)
    if issues and not (p.get('translation') or p.get('zh')):
        p.pop('model',None)
    return tuple(issues)

def project_notes(records):
    """Hide only a redundant English paragraph in the public projection.

    Older records can have a useful Chinese explanation even if the English
    paragraph repeats the heading. Never count those as bilingual.
    """
    chinese_only = 0
    for p in records:
        if (p.get('model','').startswith(AUTO) and
                restates(p['title'],p.get('translation'),p.get('zh'),p.get('en')) == 'en'):
            p.pop('en')
            chinese_only += 1
    return chinese_only


def audit_snapshot(groups, reviewed):
    """Keep an auditable coverage count, not a claim of scientific verification."""
    checked = hidden_titles = hidden_guides = 0
    for rows in groups:
        for k, p in rows.items():
            if p.get('model','').startswith(AUTO):
                checked += 1
                for problem in screen(p, reviewed.get(k)):
                    if problem.startswith('title-'):
                        hidden_titles += 1
                    else:
                        hidden_guides += 1
    return dict(checked=checked, hiddenTitles=hidden_titles, hiddenGuides=hidden_guides)
