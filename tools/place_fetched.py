#!/usr/bin/env python3
"""read_file 로 받은 파일들을 sha256으로 찾아 사이트 폴더 제자리에 놓습니다.

사용법:
  python3 tools/place_fetched.py <페이지> <list_files 결과.json> <받은 파일이 있는 폴더> [<폴더> ...]
가져올 목록은 sync_plan.py 와 같은 기준으로 다시 계산합니다.
"""
import hashlib, json, os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from sync_plan import site_path  # noqa: E402


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main():
    page, listing_path, dirs = sys.argv[1], sys.argv[2], sys.argv[3:]
    plan = json.loads(subprocess.check_output([sys.executable, os.path.join(ROOT, 'tools', 'sync_plan.py'), page, listing_path]))
    listing = json.load(open(listing_path, encoding='utf-8'))
    want = {f['path']: f['sha256'] for f in (listing['files'] if isinstance(listing, dict) else listing)}
    have = {}
    for d in dirs:
        for n in os.listdir(d):
            p = os.path.join(d, n)
            if os.path.isfile(p):
                have.setdefault(sha(p), p)
    missing = []
    for p in plan['fetch']:
        src = have.get(want[p])
        if not src:
            missing.append(p)
            continue
        dst = site_path(page, p)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
        print('placed', p)
    if missing:
        print('MISSING', json.dumps(missing, ensure_ascii=False))
        sys.exit(1)


if __name__ == '__main__':
    main()
