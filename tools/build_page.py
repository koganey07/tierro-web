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
    # 아티팩트가 게시할 때 씌운 <!doctype …<body> … </body></html> 껍데기 벗기기
    if frag.lstrip().lower().startswith('<!doctype'):
        frag = frag[frag.index('<body>') + 6:]
        if frag.rstrip().endswith('</body></html>'):
            frag = frag.rstrip()[:-len('</body></html>')]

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

    # 사이트 안의 링크(/로 시작)는 같은 탭에서 열기. 바깥 링크는 그대로 새 탭
    def same_tab(m):
        tag = m.group(0)
        if not re.search(r'\bhref="/(?!/)', tag):
            return tag
        tag = re.sub(r'\s+target="_blank"', '', tag)
        tag = re.sub(r'\s+rel="noopener(?: noreferrer)?"', '', tag)
        return tag.replace(' (새 탭)', '').replace(' (new tab)', '')
    body = re.sub(r'<a\b[^>]*>', same_tab, body)

    # 공개 설정 합치기 (항목별 3-way): 사이트에서 바꾼 항목은 사이트 값, 나머지는 아티팩트 값
    note = 'ARTIFACT_STATE'
    out_path = os.path.join(folder, 'index.html')
    base_path = os.path.join(ROOT, 'tools', 'base', (a.page or '_home') + '.json')
    art_m = STATE_RE.search(body)
    art = json.loads(art_m.group(1)) if art_m else None
    if art is not None and os.path.exists(out_path) and os.path.exists(base_path):
        cur = STATE_RE.search(open(out_path, encoding='utf-8').read())
        site = json.loads(cur.group(1)) if cur else {}
        if site.get('_by') == 'web':
            base = json.load(open(base_path, encoding='utf-8'))
            merged = json.loads(json.dumps(art))
            changed = []
            for sec in set(site) | set(base):
                if sec.startswith('_') or not isinstance(site.get(sec, {}), dict):
                    continue
                s_sec, b_sec = site.get(sec, {}), base.get(sec, {})
                for k in set(s_sec) | set(b_sec):
                    if s_sec.get(k) != b_sec.get(k):  # 사이트에서 바꾼 항목
                        merged.setdefault(sec, {})
                        if k in s_sec:
                            merged[sec][k] = s_sec[k]
                        else:
                            merged[sec].pop(k, None)
                        changed.append(f'{sec}.{k}')
            if changed:
                text = json.dumps(merged, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
                body = STATE_RE.sub(lambda _: '<script id="pub-state" type="application/json">' + text + '</script>', body, count=1)
                if merged != art:
                    note = 'WEB_NEWER ' + text + '  # 사이트에서 바꾼 항목: ' + ', '.join(sorted(changed))
                art = merged
    if art is not None:
        os.makedirs(os.path.dirname(base_path), exist_ok=True)
        json.dump(art, open(base_path, 'w', encoding='utf-8'), ensure_ascii=False)

    count_tag = ''
    if meta.get('count'):
        count_tag = '<script>TIERRO.count(%s, %s);</script>' % (json.dumps(meta['count'][0], ensure_ascii=False), json.dumps(meta['count'][1], ensure_ascii=False))
    extra = []
    if meta.get('description'):
        extra.append(f'<meta name="description" content="{esc(meta["description"])}">')
        extra.append(f'<meta property="og:description" content="{esc(meta["description"])}">')
    origin = cfg.get('origin', '').rstrip('/')
    absu = lambda u: origin + u if u.startswith('/') else u   # 미리보기 이미지는 절대 주소여야 카톡·페북·링크드인이 읽음
    extra.append('<meta property="og:type" content="website">')
    extra.append(f'<meta property="og:site_name" content="티에로 스튜디오 · TIERRO STUDIO">')
    extra.append(f'<meta property="og:url" content="{esc(origin + "/" + (a.page + "/" if a.page else ""))}">')
    extra.append(f'<link rel="canonical" href="{esc(origin + "/" + (a.page + "/" if a.page else ""))}">')
    if meta.get('og_title'):
        extra.append(f'<meta property="og:title" content="{esc(meta["og_title"])}">')
    if meta.get('og_image'):
        extra.append(f'<meta property="og:image" content="{esc(absu(meta["og_image"]))}">')
        extra.append('<meta name="twitter:card" content="summary_large_image">')
    extra.append('<link rel="alternate" type="application/json" title="works" href="/works.json">')
    if meta.get('icon'):
        extra.append(f'<link rel="icon" href="{esc(meta["icon"])}">')

    html = '\n'.join([
        '<!doctype html>', '<html lang="ko">', '<head>', '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">',
        *extra, BASE_STYLE, '<script src="/_tierro/admin.js"></script>', '<script src="/_tierro/count.js"></script>',
        *head_parts, '</head>', '<body>', body, count_tag, '<script src="/_tierro/deeplink.js" defer></script>', '</body>', '</html>', ''])
    open(out_path, 'w', encoding='utf-8').write(html)
    print(note)


if __name__ == '__main__':
    main()
