"""Interactive replacement for one private server credential. No key arguments."""
import argparse
import getpass
import http.client
import json
import os
from pathlib import Path
import re
import ssl
import sys
import tempfile
import warnings


def accepted(token):
    """A non-generating API request, with no redirect or response logging."""
    conn = http.client.HTTPSConnection('api.deepseek.com', timeout=15, context=ssl.create_default_context())
    try:
        conn.request('GET', '/models', headers={'Authorization': 'Bearer ' + token})
        reply = conn.getresponse()
        if reply.status != 200:
            return False
        data = json.loads(reply.read(64000))
        return any(r.get('id') == 'deepseek-flash' for r in data['data'])
    finally:
        conn.close()


def replace(home, token):
    home = Path(home)
    if (home.is_symlink() or home.stat().st_uid != os.getuid()
            or home.stat().st_mode & 0o077 or not (home/'reading.json').is_file()):
        raise ValueError('private server directory required')
    if not re.fullmatch(r'sk-[A-Za-z0-9_-]{20,180}', token) or not accepted(token):
        return False
    # Do not replace the working credential on network, format or write failure.
    fd, tmp = tempfile.mkstemp(prefix='.credential-', dir=home)
    try:
        with os.fdopen(fd, 'w', encoding='ascii') as f:
            f.write(token + '\n')
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, home / 'deepseek.key')
    finally:
        Path(tmp).unlink(missing_ok=True)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--home', required=True, type=Path)
    home = parser.parse_args().home
    os.umask(0o077)
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        raise SystemExit('请使用交互式终端，输入将隐藏。')
    warnings.simplefilter('error', getpass.GetPassWarning)
    try:
        ok = replace(home, getpass.getpass('输入新的 DeepSeek API Key，输入时不显示字符。按回车确认，留空取消。 ').strip())
    except (Exception, KeyboardInterrupt):
        ok = False
    if not ok:
        raise SystemExit('未更换。请核对密钥、网络与服务权限。')
    print('新密钥已通过模型列表验证并保存。后续请求将自动使用新密钥。')


if __name__ == '__main__':
    main()
