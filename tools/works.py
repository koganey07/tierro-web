#!/usr/bin/env python3
"""public/works.json 관리 (작품 목록 · 공유 주소 · 알림 표시).

  python3 tools/works.py build
      works.json 검사 + 따로 페이지가 없는 작품(단편 등)의 공유 페이지를 works_pages.json 으로 만듦
      (public/<folder>/index.html, 미리보기 이미지·제목 포함). 맨 위 updatedAt 도 맞춤.

  python3 tools/works.py touch <id 또는 사이트 폴더> [--announce "한 줄 설명"] [--when ISO시각]
      작품을 수정했을 때. updatedAt 을 지금(또는 --when)으로 바꿈.
      --announce 를 주면 "announce": true 와 "note" 를 넣고, 안 주면 둘 다 뺌.
      알릴 만한 수정 = 새 회차·새 영상·새 웹툰처럼 방문자가 새로 볼 것이 생긴 경우, 새 작품 공개.
      알리지 않는 수정 = 오타·디자인·버튼·공개 설정 정리·섬네일 교체 같은 손질.

새 작품: works.json 의 works 에 항목을 추가(id는 바꾸지 않는 영문 소문자-하이픈 이름)하고,
IP 페이지면 sites.json 의 해당 페이지에 "work_id", 단편 등은 works_pages.json 에 항목을 넣은 뒤 build.
"""
import json, os, sys, argparse, html
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKS = os.path.join(ROOT, 'public', 'works.json')
PAGES = os.path.join(ROOT, 'tools', 'works_pages.json')
SITES = os.path.join(ROOT, 'tools', 'sites.json')
KST = timezone(timedelta(hours=9))
TYPES = {'video', 'image', 'text'}
KEYS = ['id', 'title', 'summary', 'type', 'createdAt', 'updatedAt', 'url', 'image', 'announce', 'note']


def load():
    return json.load(open(WORKS, encoding='utf-8'))


def save(doc):
    doc['works'] = [{k: w[k] for k in KEYS if k in w} | {k: v for k, v in w.items() if k not in KEYS} for w in doc['works']]
    doc['updatedAt'] = max(w['updatedAt'] for w in doc['works'])
    with open(WORKS, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
        f.write('\n')


def check(doc):
    origin = doc['site'].rstrip('/')
    seen, errs = set(), []
    for w in doc['works']:
        i = w.get('id', '')
        if not i or i in seen or i != i.lower() or not all(c.isalnum() or c == '-' for c in i):
            errs.append(f'id 문제: {i!r}')
        seen.add(i)
        for k in ['title', 'summary', 'type', 'createdAt', 'updatedAt', 'url', 'image']:
            if not w.get(k):
                errs.append(f'{i}: {k} 없음')
        if w.get('type') not in TYPES:
            errs.append(f'{i}: type 은 video/image/text 중 하나')
        for k in ['url', 'image']:
            u = w.get(k, '')
            if not u.startswith(origin + '/'):
                errs.append(f'{i}: {k} 는 {origin}/ 로 시작하는 절대 주소')
            else:
                rel = u[len(origin):].split('?')[0]
                path = os.path.join(ROOT, 'public', rel.lstrip('/'))
                if rel.endswith('/'):
                    path = os.path.join(path, 'index.html')
                if k == 'image' and not os.path.exists(path):
                    errs.append(f'{i}: 이미지 파일 없음 {rel}')
        for k in ['createdAt', 'updatedAt']:
            try:
                datetime.fromisoformat(w[k])
            except Exception:
                errs.append(f'{i}: {k} 형식(ISO 8601)')
        if 'announce' in w and w['announce'] is not True:
            errs.append(f'{i}: announce 는 true 이거나 아예 없음')
    return errs


PAGE = '''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title} · 티에로 스튜디오</title>
<meta name="description" content="{summary}">
<meta property="og:type" content="video.other">
<meta property="og:site_name" content="티에로 스튜디오 · TIERRO STUDIO">
<meta property="og:title" content="{title} · 티에로 스튜디오">
<meta property="og:description" content="{summary}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{image}">
<meta property="og:video" content="{video_abs}">
<meta property="og:video:type" content="video/mp4">
<meta property="og:video:width" content="{w}">
<meta property="og:video:height" content="{h}">
<meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="{url}">
<link rel="icon" href="/img/twin-y.png">
<link rel="alternate" type="application/json" title="works" href="/works.json">
<style>
:root{{color-scheme:light;--ink:#14161c;--mute:#6b7080;--line:#dfe2ea;--b:#2f5bd3;--bg:#f4f6fa}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:"Pretendard","Apple SD Gothic Neo","Noto Sans KR",system-ui,sans-serif;-webkit-font-smoothing:antialiased}}
.wrap{{max-width:1040px;margin:0 auto;padding:0 20px}}
header{{border-bottom:1px solid var(--line);background:rgba(244,246,250,.92);position:sticky;top:0;backdrop-filter:blur(8px)}}
header .wrap{{display:flex;align-items:center;justify-content:space-between;height:60px}}
.mark{{display:flex;align-items:center;gap:8px;font-weight:800;letter-spacing:.04em;color:var(--ink);text-decoration:none}}
.dots{{display:inline-flex;gap:2px}}.dots i{{width:10px;height:10px;transform:rotate(45deg);border-radius:2px;background:#5a6b3a}}.dots i+i{{background:var(--b)}}
.back{{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.78rem;letter-spacing:.08em;color:var(--mute);text-decoration:none}}
.back:hover{{color:var(--ink)}}
main{{padding:36px 0 64px}}
.kicker{{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.72rem;letter-spacing:.3em;color:var(--mute);margin:0 0 10px}}
h1{{margin:0;font-size:clamp(1.8rem,4.5vw,2.8rem);letter-spacing:-.03em;line-height:1.15}}
h1 small{{display:block;margin-top:8px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-weight:400;font-size:.72rem;letter-spacing:.34em;color:var(--mute)}}
.player{{margin:28px 0 20px;background:#000;border-radius:16px;overflow:hidden}}
.player video{{display:block;width:100%;height:auto;max-height:80vh;aspect-ratio:{w}/{h};background:#000}}
.summary{{font-size:1.05rem;line-height:1.75;max-width:720px;margin:0}}
.meta{{display:flex;gap:16px;margin-top:14px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.74rem;color:var(--mute)}}
.more{{display:inline-block;margin-top:32px;padding:12px 20px;border-radius:999px;background:var(--ink);color:#fff;text-decoration:none;font-size:.92rem}}
footer{{border-top:1px solid var(--line);padding:24px 0;color:var(--mute);font-size:.78rem}}
</style>
<script src="/_tierro/count.js"></script>
</head>
<body>
<header><div class="wrap"><a class="mark" href="/"><span class="dots" aria-hidden="true"><i></i><i></i></span>TIERRO</a><a class="back" href="/#shorts">← 단편 전체 · All Shorts</a></div></header>
<main><div class="wrap">
  <p class="kicker">SHORT · 단편</p>
  <h1>{title}<small>{en}</small></h1>
  <div class="player"><video controls playsinline preload="metadata" poster="{poster}" width="{w}" height="{h}"><source src="{video}" type="video/mp4"></video></div>
  <p class="summary">{summary}</p>
  <div class="meta"><span>{dur}</span><span>티에로 스튜디오</span></div>
  <a class="more" href="/">티에로 스튜디오의 다른 작품 보기 →</a>
</div></main>
<footer><div class="wrap">© 2026 TIERRO STUDIO</div></footer>
<script>TIERRO.count({count_path}, {count_title});</script>
</body>
</html>
'''


def build():
    doc = load()
    errs = check(doc)
    pages = {k: v for k, v in json.load(open(PAGES, encoding='utf-8')).items() if not k.startswith('_')}
    origin = doc['site'].rstrip('/')
    byid = {w['id']: w for w in doc['works']}
    for i, p in pages.items():
        w = byid.get(i)
        if not w:
            errs.append(f'works_pages.json 의 {i} 가 works.json 에 없음')
            continue
        if w['url'] != f"{origin}/{p['folder']}/":
            errs.append(f"{i}: url 이 {origin}/{p['folder']}/ 이어야 함")
        e = lambda s: html.escape(str(s), quote=True)
        out = PAGE.format(title=e(w['title']), summary=e(w['summary']), url=e(w['url']), image=e(w['image']),
                          en=e(p.get('en', '')), video=e(p['video']), video_abs=e(origin + p['video']),
                          poster=e(p['poster']), w=p['w'], h=p['h'], dur=e(p.get('dur', '')),
                          count_path=json.dumps(f"/go/{i}/"), count_title=json.dumps(w['title'], ensure_ascii=False))
        d = os.path.join(ROOT, 'public', p['folder'])
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(out)
    sites = json.load(open(SITES, encoding='utf-8'))
    for folder, meta in sites['pages'].items():
        wid = meta.get('work_id')
        if wid and wid not in byid:
            errs.append(f'sites.json {folder!r} 의 work_id {wid} 가 works.json 에 없음')
        if wid and byid.get(wid) and byid[wid]['url'] != f'{origin}/{folder}/':
            errs.append(f'{wid}: url 이 {origin}/{folder}/ 이어야 함')
    save(doc)
    if errs:
        print('문제:\n  ' + '\n  '.join(errs))
        sys.exit(1)
    print(f'ok · 작품 {len(doc["works"])}개 · 공유 페이지 {len(pages)}개')


def touch(key, announce=None, when=None):
    doc = load()
    sites = json.load(open(SITES, encoding='utf-8'))
    wid = sites['pages'].get(key, {}).get('work_id', key)
    w = next((x for x in doc['works'] if x['id'] == wid), None)
    if not w:
        sys.exit(f'작품을 찾지 못함: {key}')
    w['updatedAt'] = when or datetime.now(KST).replace(microsecond=0).isoformat()
    if announce:
        w['announce'] = True
        w['note'] = announce
    else:
        w.pop('announce', None)
        w.pop('note', None)
    save(doc)
    print(f"{wid}: updatedAt={w['updatedAt']}" + (f" announce: {announce}" if announce else ''))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('build')
    t = sub.add_parser('touch')
    t.add_argument('key')
    t.add_argument('--announce')
    t.add_argument('--when')
    a = ap.parse_args()
    if a.cmd == 'build':
        build()
    else:
        touch(a.key, a.announce, a.when)
