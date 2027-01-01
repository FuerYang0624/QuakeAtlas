"""Save validated readings without rewriting or rebuilding the research database.

The origin repeats the checks against immutable blobs before the push.
The public workflow still builds and validates the entire release.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from itertools import zip_longest
import hashlib
import json
import re
import subprocess

from fetch import DATA, asdate, pack, write
from notes import audit_public_note, consistent_subject, translated_title
from reading_guard import guide_problem, title_problem, restates

FIELDS = {'model', 'zh', 'en', 'translation'}
UNSAFE = re.compile(r'(?i)[\x00-\x1f<>]|https?://|www\.|[\w.]+@[\w.-]+\.[a-z]{2,}|sk-[a-z0-9_-]{16,}|bearer\s+\S+|-{5}BEGIN\s+')


def check_row(old, new, *, deepseek=True):
    if old.get('model') == '整理':
        raise ValueError('Curated record')
    changes = {k for k in old.keys() | new.keys() if old.get(k) != new.get(k) or (k in old) != (k in new)}
    # Python considers 1, 1.0 and True equal. Compare encoded metadata too.
    def metadata(row):
        return pack({k: v for k,v in row.items() if k not in FIELDS})
    if (metadata(old) != metadata(new) or not changes <= FIELDS
            or not changes - {'model'}):
        raise ValueError('Unexpected metadata edit')
    if not new.get('model', '').startswith(('Qwen', 'DeepSeek')):
        raise ValueError('Missing provenance')
    if deepseek and ('zh' in changes or not old.get('model') or old.get('model') == '题录') and new.get('model') != 'DeepSeek Flash':
        raise ValueError('Unexpected engine')
    if 'zh' in changes and 'en' not in changes or 'en' in changes and 'zh' not in changes:
        raise ValueError('Incomplete pair')
    for field in changes:
        v = new.get(field)
        if not isinstance(v, str) or not v.strip() or UNSAFE.search(v):
            raise ValueError('Unsafe note')
        if field != 'model' and old.get(field):
            raise ValueError('Overwriting a published field')
    if 'translation' in changes:
        t = new['translation']
        if (old.get('publisherTitle') or len(t)>440 or title_problem(new['title'],t,strict=True)
                or not translated_title(t,new['title'])):
            raise ValueError('Title validation')
    if 'zh' in changes:
        a, b = new['zh'], new['en']
        if (not 26<=len(a)<250 or not 8<=len(b.split()) or len(b)>=510
                or a[-1] not in '。！？' or b[-1] not in '.?!'
                or restates(new['title'],new.get('translation'),a,b)
                or guide_problem(new['title'],a,b)
                or not consistent_subject(new['title'],a+' '+b)):
            raise ValueError('Guide validation')
    copy = dict(new)
    audit_public_note(copy)
    if any(copy.get(f) != new.get(f) for f in changes):
        raise ValueError('Unstable reading')
    return True


def commit(changed, linked, folder=DATA, *, deepseek=True):
    """Keep original ordering, line count, all metadata and unrelated rows."""
    buckets = defaultdict(dict)
    for k, record in changed.items():
        if record['id'] != k:
            raise ValueError('Unexpected DOI')
        name = hashlib.sha256(k.encode()).hexdigest()[0]
        path = folder / 'works' / (name+'.jsonl') if k in linked else folder / 'subjects.jsonl'
        buckets[path][k] = record
    replacements = {}
    for path, wanted in buckets.items():
        lines = path.read_bytes().splitlines(keepends=True)
        prefix = {('{"id":'+pack(k)+',').encode():k for k in wanted}
        done = set()
        for i, line in enumerate(lines):
            if not line.startswith(tuple(prefix)):
                continue
            before = json.loads(line)
            k = before['id']
            after = wanted[k]
            if k in done:
                raise ValueError('Duplicate ID')
            check_row(before, after, deepseek=deepseek)
            lines[i] = (pack(after)+'\n').encode()
            done.add(k)
        if done != wanted.keys():
            raise ValueError('Missing reading destination')
        replacements[path] = b''.join(lines)
    for path, content in replacements.items():
        tmp = path.with_suffix('.reading-stage')
        tmp.write_bytes(content)
        tmp.replace(path)


def verify_status(before, after):
    before = dict(before)
    after = dict(after)
    before.pop('ai',None)
    ai = after.pop('ai')
    if (pack(before) != pack(after) or set(ai) != {'at','state','engine','completed','attempted'}
            or ai['state'] != 'ok' or ai['engine'] != 'DeepSeek Flash'
            or type(ai['completed']) is not int or type(ai['attempted']) is not int
            or not 1 <= ai['completed'] <= ai['attempted'] <= 48
            or not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ',ai['at']) or not asdate(ai['at'])):
        raise ValueError('Unexpected reading receipt')
    return ai['completed']


def verify(cwd: Path, base, names):
    """Independent comparison with the checked-out HEAD, not a worker receipt."""
    expected = None
    altered = set()
    for path in names:
        if not re.fullmatch(r'data/(?:status\.json|subjects\.jsonl|works/[0-9a-f]\.jsonl)', path):
            raise ValueError('Unexpected reading file')
        old = subprocess.check_output(['git','show',base+':'+path],cwd=cwd,timeout=30)
        new = (cwd/path).read_bytes()
        if path == 'data/status.json':
            expected = verify_status(json.loads(old),json.loads(new))
            continue
        for a, b in zip_longest(old.splitlines(),new.splitlines()):
            if not a or not b:
                raise ValueError('Changed record count')
            if a == b:
                continue
            previous = json.loads(a)
            current = json.loads(b)
            if previous['id'] in altered or pack(current).encode() != b:
                raise ValueError('Noncanonical or duplicate record')
            check_row(previous,current)
            altered.add(previous['id'])
    if expected != len(altered) or not 1 <= len(altered) <= 24:
        raise ValueError('Reading count mismatch')
    print('Validated changed readings',len(altered),flush=True)
