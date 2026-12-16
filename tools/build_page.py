#!/usr/bin/env python3
"""아티팩트 본문(src/page.html) → 사이트용 index.html 만들기.

사용법:
  python3 tools/build_page.py <페이지> [--artifact-time 2026-12-14T16:55:53Z]
    <페이지>: 스튜디오 홈은 "" , IP는 "uv" 처럼 폴더 이름
  미리 <폴더>/src/page.html 에 아티팩트의 index.html 을 그대로 넣어 둡니다.

공개 설정(pub-state) 규칙:
  - 사이트의 작업자 패널에서 바꾼 설정(_by: "web")이 아티팩트 마지막 수정보다 최근이면
    사이트 설정을 지키고, 출력에 WEB_NEWER 를 표시합니다(그 설정을 아티팩트에도 되돌려 넣기).
  - 그 밖에는 아티팩트의 설정을 씁니다.
"""
import json, re, sys, os, argparse
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_RE = re.compile(r'<script id="pub-state" type="application/json">([\s\S]*?)</script>')
HEADISH = re.compile(r'\s*(<title>[\s\S]*?</title>|<meta\b[^>]*>|<link\b[^>]*>|<style\b[\s\S]*?</style>)', re.I)
BASE_STYLE = ('<style>:root{color-scheme:light;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);'
              'padding-bottom:env(safe-area-inset-bottom,0px)}html{scroll-padding-top:env(safe-area-inset-top,0px)}'
              'body{margin:0;padding:0}img{max-width:100%}[hidden]:not([hidden=until-found i]){display:none!important}</style>')


def esc(s):
    return (s or '').replace('&', '&amp;').replace('"', '&quot;').replace('<', '&lt;')


def parse_time(s):
    if not s:
        return None
    return datetime.fromisoformat(s.replace('Z', '+00:00'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('page')
    ap.add_argument('--artifact-time', default=None, help='아티팩트 마지막 수정 시각 (ISO, UTC)')
    a = ap.parse_args()

    cfg = json.load(open(os.path.join(ROOT, 'tools', 'sites.json'), encoding='utf-8'))
    meta = cfg['pages'].get(a.page, {})
    SITE = os.path.join(ROOT, 'public')
    folder = os.path.join(SITE, a.page) if a.page else SITE
    frag = open(os.path.join(folder, 'src', 'page.html'), encoding='utf-8').read()

    # 앞쪽의 title/meta/link/style 은 <head> 로
    head_parts, pos = [], 0
    while True:
        m = HEADISH.match(frag, pos)
        if not m:
            break
        head_parts.append(m.group(1))
        pos = m.end()
    body = frag[pos:].strip()

    # 이미 옮긴 IP 링크는 사이트 주소로
    for old, new in cfg.get('links', {}).items():
        body = body.replace(old, new)

    # 공개 설정 합치기
    note = 'ARTIFACT_STATE'
    out_path = os.path.join(folder, 'index.html')
    if os.path.exists(out_path):
        cur = STATE_RE.search(open(out_path, encoding='utf-8').read())
        if cur:
            try:
                site = json.loads(cur.group(1))
            except ValueError:
                site = {}
            t_site, t_art = parse_time(site.get('_t')), parse_time(a.artifact_time)
            if site.get('_by') == 'web' and t_site and (t_art is None or t_site > t_art):
                body = STATE_RE.sub(lambda _: cur.group(0), body, count=1)
                note = 'WEB_NEWER ' + json.dumps({'works': site.get('works', {}), 'shorts': site.get('shorts', {})}, ensure_ascii=False)

    extra = []
    if meta.get('description'):
        extra.append(f'<meta name="description" content="{esc(meta["description"])}">')
        extra.append(f'<meta property="og:description" content="{esc(meta["description"])}">')
    if meta.get('og_title'):
        extra.append(f'<meta property="og:title" content="{esc(meta["og_title"])}">')
    if meta.get('og_image'):
        extra.append(f'<meta property="og:image" content="{esc(meta["og_image"])}">')
    if meta.get('icon'):
        extra.append(f'<link rel="icon" href="{esc(meta["icon"])}">')

    html = '\n'.join([
        '<!doctype html>', '<html lang="ko">', '<head>', '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">',
        *extra, BASE_STYLE, '<script src="/_tierro/admin.js"></script>',
        *head_parts, '</head>', '<body>', body, '</body>', '</html>', ''])
    open(out_path, 'w', encoding='utf-8').write(html)
    print(note)


if __name__ == '__main__':
    main()
