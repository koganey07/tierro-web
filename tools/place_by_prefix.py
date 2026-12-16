#!/usr/bin/env python3
"""처음 옮길 때 쓰는 간단 배치: "경로 sha256앞부분" 목록으로 받은 파일을 제자리에 놓습니다.

사용법: python3 tools/place_by_prefix.py <페이지> <목록.txt> <받은 파일 폴더>
  목록.txt 한 줄: <아티팩트 경로> <sha256 앞 12자 이상>
"""
import hashlib, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from sync_plan import site_path  # noqa: E402

page, listing, src = sys.argv[1:4]
have = {}
for n in os.listdir(src):
    p = os.path.join(src, n)
    if os.path.isfile(p):
        have[hashlib.sha256(open(p, 'rb').read()).hexdigest()] = p
missing = []
for line in open(listing, encoding='utf-8'):
    if not line.strip():
        continue
    path, pre = line.split()
    hit = next((v for k, v in have.items() if k.startswith(pre)), None)
    if not hit:
        missing.append(path)
        continue
    dst = site_path(page, path)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(hit, dst)
print('placed', sum(1 for l in open(listing) if l.strip()) - len(missing), 'missing', missing)
sys.exit(1 if missing else 0)
