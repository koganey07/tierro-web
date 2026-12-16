#!/usr/bin/env python3
"""아티팩트 파일 목록과 사이트 저장소를 비교해서 무엇을 가져올지 알려 줍니다.

사용법:
  python3 tools/sync_plan.py <페이지> <list_files 결과.json>
    <페이지>: 스튜디오 홈은 "" , IP는 "uv" 처럼 tools/sites.json 의 키
    list_files 결과: claude-artifacts list_files 가 돌려준 JSON (files 배열 포함)

출력(JSON):
  fetch    : 새로 가져와야 하는 아티팩트 경로 (4MiB 이하)
  too_big  : 4MiB 초과라 아티팩트에서 꺼낼 수 없는 경로 (사람이 직접 올려야 함)
  removed  : 아티팩트에서 사라진 사이트 파일 (지우기 전 확인)
  same     : 바뀌지 않은 파일 수

경로 규칙: 아티팩트 index.html → public/<페이지>/src/page.html,
           그 밖의 파일 p → public/<페이지>/p  (src/page.html 은 index.html 과 같아 건너뜀)
"""
import hashlib, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIMIT = 4 * 1024 * 1024
OWN = {'index.html', 'src/page.html', '_headers'}


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def site_path(page, p):
    base = os.path.join(ROOT, 'public', page) if page else os.path.join(ROOT, 'public')
    return os.path.join(base, 'src', 'page.html') if p == 'index.html' else os.path.join(base, p)


def main():
    page, listing = sys.argv[1], json.load(open(sys.argv[2], encoding='utf-8'))
    files = listing['files'] if isinstance(listing, dict) else listing
    cfg = json.load(open(os.path.join(ROOT, 'tools', 'sites.json'), encoding='utf-8'))
    own = cfg['pages'].get(page, {}).get('own_media', {})
    manual = tuple(cfg['pages'].get(page, {}).get('manual_prefixes', []))
    out = {'fetch': [], 'too_big': [], 'manual': [], 'removed': [], 'same': 0}
    seen = set()
    for f in files:
        p = f['path']
        if p == 'src/page.html':
            continue
        local = site_path(page, p)
        seen.add(os.path.normpath(local))
        if os.path.exists(local) and f.get('sha256') and (own.get(p) == f['sha256'] or sha(local) == f['sha256']):
            out['same'] += 1
        elif manual and p.startswith(manual):
            out['manual'].append(p)
        elif f.get('size', 0) > LIMIT:
            out['too_big'].append({'path': p, 'size': f['size']})
        else:
            out['fetch'].append(p)
    base = os.path.join(ROOT, 'public', page) if page else os.path.join(ROOT, 'public')
    skip_dirs = {os.path.join(base, '_tierro')}
    if not page:  # 스튜디오 홈 폴더 안의 IP 폴더는 비교하지 않음
        skip_dirs |= {os.path.join(base, k) for k in cfg['pages'] if k}
    for d, dirs, names in os.walk(base):
        if any(d == s or d.startswith(s + os.sep) for s in skip_dirs):
            continue
        for n in names:
            full = os.path.normpath(os.path.join(d, n))
            rel = os.path.relpath(full, base).replace(os.sep, '/')
            if rel in OWN or full in seen:
                continue
            out['removed'].append(rel)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
