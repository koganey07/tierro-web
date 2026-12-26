#!/usr/bin/env python3
"""public/works.json 만들기 · 고치기 (작품 조각 목록 · 고유 주소 · 미리보기 · 알림 표시).

  python3 tools/works.py build
      설정(tools/works_config.json)에 따라 각 IP 페이지를 방문자 화면 그대로 열어, 지금 공개된 조각
      (에피소드·웹툰·영상 …)을 모아 works.json 을 새로 씀. 조각마다 공유 페이지 public/w/<id>/ 를 만들고
      (미리보기 이미지·제목, 열면 그 조각으로 바로 이동), 단편은 public/shorts/<id>/ 재생 페이지를 만듦.
      - 처음 보는 조각 = 새로 공개 → createdAt=updatedAt=지금, "announce": true
      - 조각의 파일(본문·이미지·영상)이나 제목·소개가 바뀜 → updatedAt=지금 (announce 는 내림)
      - 비공개로 돌아간 조각은 목록과 공유 페이지에서 빠짐
      필요: playwright (pip install playwright && playwright install chromium)

  python3 tools/works.py touch <id> [--announce "한 줄 설명"]
      build 가 못 알아채는 수정(예: 같은 파일 이름의 이미지만 손봄)을 기록하거나, 수정에 알림을 붙일 때.
      --announce 없이 쓰면 updatedAt 만 지금으로, 알림 표시는 내림.

  python3 tools/works.py quiet <id>
      build 가 새 조각/수정으로 잡았지만 알릴 일이 아닐 때 announce 만 내림.
"""
import json, os, sys, re, argparse, html, hashlib, subprocess, threading, shutil
from datetime import datetime, timezone, timedelta
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, 'public')
WORKS = os.path.join(PUB, 'works.json')
CONFIG = os.path.join(ROOT, 'tools', 'works_config.json')
STATE = os.path.join(ROOT, 'tools', 'works_state.json')
SITES = os.path.join(ROOT, 'tools', 'sites.json')
KST = timezone(timedelta(hours=9))
KEYS = ['id', 'title', 'summary', 'type', 'createdAt', 'updatedAt', 'url', 'image', 'announce', 'note', 'work', 'kind']
now = lambda: datetime.now(KST).replace(microsecond=0).isoformat()
esc = lambda s: html.escape(str(s), quote=True)


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except FileNotFoundError:
        return d


def jsave(p, obj):
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write('\n')


# ───────── 페이지 훑기 ─────────
SCAN_JS = r'''(sec)=>{
  const vis=e=>!!(e.offsetWidth||e.offsetHeight||e.getClientRects().length);
  const txt=e=>e?e.textContent.replace(/\s+/g,' ').trim():'';
  const out=[];
  for(const b of document.querySelectorAll('button[data-n],button[data-k]')){
    if(!vis(b)||b.disabled||b.closest('nav,header,.tabs,[role=tablist]')) continue;
    const key=b.dataset.n??b.dataset.k;
    const t=b.querySelector('.ep-t');
    let name=txt(b.querySelector('.toon-title,.ep-name,b > span'));
    if(!name&&t){ const c=t.cloneNode(true); c.querySelectorAll('.ep-d,.toon-no').forEach(x=>x.remove()); name=txt(c); }
    let no=txt(b.querySelector('.ep-no,.toon-no,.ep-dot'));
    if(!no){ const bb=b.querySelector('b'); if(bb){ const c=bb.cloneNode(true); c.querySelectorAll('span').forEach(x=>x.remove()); no=txt(c);} }
    const img=b.querySelector('img');
    out.push({key, no, name, desc:txt(b.querySelector('.ep-d')), img:img?img.getAttribute('src'):null, media:null, video:false});
  }
  for(const v of document.querySelectorAll('video')){
    if(!vis(v)) continue;
    const src=v.getAttribute('src')||(v.querySelector('source')||{getAttribute:()=>null}).getAttribute('src');
    if(!src) continue;
    const box=(v.closest('.film-screen')||v).parentElement, h=box.querySelector('h3,figcaption');
    let no='', name='';
    if(h){ no=txt(h.querySelector('small')); const c=h.cloneNode(true); c.querySelectorAll('small,.len,.dur').forEach(x=>x.remove()); name=txt(c); }
    out.push({key:src.replace(/^.*\//,'').replace(/\.[a-z0-9]+$/i,''), no, name, desc:'', img:v.getAttribute('poster'), media:src, video:true});
  }
  return out;
}'''


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def scan(cfg):
    from playwright.sync_api import sync_playwright
    srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=PUB))
    srv.handle_error = lambda *a: None   # 브라우저가 영상 받기를 중간에 끊는 것은 무시
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{srv.server_address[1]}'
    found = {}
    try:
        with sync_playwright() as p:
            br = p.chromium.launch()
            pg = br.new_page(viewport={'width': 1280, 'height': 900})
            for ip in cfg['ips']:
                found[ip['id']] = {}
                for sec in ip['sections']:
                    pg.goto(f"{base}/{ip['page']}/", wait_until='load')
                    pg.wait_for_timeout(700)
                    ok = pg.evaluate("t=>{const b=document.querySelector('[data-tab=\"'+t+'\"]'); if(!b) return false; b.click(); return true}", sec['tab'])
                    if not ok:
                        raise SystemExit(f"{ip['page']}: 탭 {sec['tab']} 을 찾지 못함")
                    pg.wait_for_timeout(700)
                    items = pg.evaluate(SCAN_JS, sec)
                    seen, uniq = set(), []
                    for it in items:
                        if it['key'] not in seen:
                            seen.add(it['key']); uniq.append(it)
                    found[ip['id']][sec['tab']] = uniq
            br.close()
    finally:
        srv.shutdown()
    return found


# ───────── 조각 → 항목 ─────────
def piece_id(sec, key):
    m = re.fullmatch(r't(\d+)', key)
    if m:
        return f"trailer-{int(m[1]):02d}"
    m = re.fullmatch(r'e(\d+)(?:-(\d+))?', key)
    if m:
        return f"{sec['id']}-{int(m[1]):02d}" + (f"-part-{m[2]}" if m[2] else '')
    if key.isdigit():
        return f"{sec['id']}-{int(key):02d}"
    if key in sec.get('names', {}):
        return sec['names'][key]
    m = re.fullmatch(r'ep(\d+)', key)
    if m:
        return f"{sec['id']}-{int(m[1]):02d}"
    return f"{sec['id']}-" + re.sub(r'[^a-z0-9]+', '-', key.lower()).strip('-')


def clean_no(no):
    no = re.sub(r'\s*·\s*\d+\s*CUTS', '', no or '', flags=re.I)
    no = re.sub(r'\s*·\s*\d+:\d\d$', '', no)
    return no.strip()


def files_for(ip, sec, it):
    page = os.path.join(PUB, ip['page'])
    fs = []
    if it['img']:
        fs.append(os.path.join(page, it['img']))
    if it['media']:
        fs.append(os.path.join(page, it['media']))
    elif it['img'] and it['img'].endswith('.jpg') and os.path.exists(os.path.join(page, it['img'][:-4] + '.mp4')):
        fs.append(os.path.join(page, it['img'][:-4] + '.mp4'))
    if it['key'].isdigit():
        n = int(it['key'])
        for pat in sec.get('media', []):
            f = os.path.join(page, pat.format(n=n, n2=f'{n:02d}'))
            if os.path.exists(f):
                fs.append(f)
                if '{n2}/ko' in pat or pat.endswith('.html'):
                    break
    return [f for f in fs if os.path.exists(f)]


def digest(parts, files):
    h = hashlib.sha256('\n'.join(parts).encode())
    for f in sorted(set(files)):
        h.update(open(f, 'rb').read())
    return h.hexdigest()[:16]


def git_dates(files):
    first, last = [], []
    for f in files:
        r = subprocess.run(['git', 'log', '--format=%cI', '--', os.path.relpath(f, ROOT)], cwd=ROOT, capture_output=True, text=True).stdout.split()
        if r:
            last.append(r[0]); first.append(r[-1])
    if not first:
        return None, None
    return min(first), max(last)


def items_from(cfg, found, origin):
    out = []
    ipdesc = {k: v.get('description', '') for k, v in jload(SITES)['pages'].items()}
    for ip in cfg['ips']:
        intro_files = [os.path.join(PUB, ip['image'].lstrip('/')), os.path.join(PUB, ip['page'], 'src', 'page.html')]
        out.append(dict(id=ip['id'], title=ip['title'], summary=ip['summary'], type='text',
                        url=f"{origin}/{ip['page']}/", image=origin + ip['image'], work=ip['id'], kind='intro',
                        _hash=digest([ip['title'], ip['summary']], intro_files[:1]), _files=intro_files, _share=None))
        for sec in ip['sections']:
            for it in found[ip['id']].get(sec['tab'], []):
                pid = f"{ip['id']}-{piece_id(sec, it['key'])}"
                no = sec['no'].format(n=it['key']) if sec.get('no') else clean_no(it['no'])
                if it['key'].startswith('t') and sec['type'] == 'video' and not it['video']:
                    label = '예고편'
                    disp = it['name'].replace('예고편', '').strip()
                else:
                    label = sec['label']
                    disp = it['name'] if sec.get('title') == 'name' else ' '.join(x for x in [no, it['name']] if x)
                title = f"{ip['title']} · {label} {disp}".strip()
                summary = it['desc'] or f"{label} {disp} · {ipdesc.get(ip['page'], ip['summary'])}"
                if sec.get('note'):
                    summary += f" ({sec['note']})"
                if sec['type'] == 'text' or not it['img']:
                    image = origin + ip['image']
                else:
                    image = f"{origin}/{ip['page']}/{it['img'].lstrip('/')}"
                fs = files_for(ip, sec, it)
                out.append(dict(id=pid, title=title, summary=summary, type=sec['type'],
                                url=f"{origin}/w/{pid}/", image=image, work=ip['id'],
                                kind='trailer' if label == '예고편' else sec['id'],
                                _hash=digest([title, summary, image], fs), _files=fs,
                                _share=f"/{ip['page']}/#{sec['tab']}/{it['key']}"))
    for sid, s in cfg['shorts'].items():
        fs = [os.path.join(PUB, s['poster'].lstrip('/')), os.path.join(PUB, s['video'].lstrip('/'))]
        out.append(dict(id=sid, title=s['title'], summary=s['summary'], type='video',
                        url=f"{origin}/{s['folder']}/", image=origin + s['poster'], work=sid, kind='short',
                        _hash=digest([s['title'], s['summary']], fs), _files=fs, _share=None, _short=s))
    return out


# ───────── 페이지 쓰기 ─────────
SHARE = '''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{summary}">
<meta property="og:type" content="{ogtype}">
<meta property="og:site_name" content="티에로 스튜디오 · TIERRO STUDIO">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{summary}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{image}">
<meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="{url}">
<link rel="icon" href="/img/twin-y.png">
<script>location.replace({target});</script>
<style>body{{margin:0;min-height:100vh;display:grid;place-items:center;font-family:system-ui,sans-serif;background:#f4f6fa;color:#14161c}}a{{color:#2f5bd3}}</style>
</head>
<body><p><a href="{target_attr}">{title} 보러 가기 →</a></p></body>
</html>
'''

SHORT = open(os.path.join(ROOT, 'tools', 'short_page.html'), encoding='utf-8').read() if os.path.exists(os.path.join(ROOT, 'tools', 'short_page.html')) else None


def write_pages(items, origin):
    keep = set()
    wdir = os.path.join(PUB, 'w')
    for w in items:
        if w['_share']:
            d = os.path.join(wdir, w['id'])
            os.makedirs(d, exist_ok=True)
            keep.add(w['id'])
            open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(SHARE.format(
                title=esc(w['title'] + ' · 티에로 스튜디오'), summary=esc(w['summary']), url=esc(w['url']),
                image=esc(w['image']), ogtype='video.other' if w['type'] == 'video' else 'article',
                target=json.dumps(w['_share']), target_attr=esc(w['_share'])))
        if w.get('_short'):
            s = w['_short']
            d = os.path.join(PUB, s['folder'])
            os.makedirs(d, exist_ok=True)
            open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(SHORT.format(
                title=esc(w['title']), summary=esc(w['summary']), url=esc(w['url']), image=esc(w['image']),
                en=esc(s.get('en', '')), video=esc(s['video']), video_abs=esc(origin + s['video']),
                poster=esc(s['poster']), w=s['w'], h=s['h'], dur=esc(s.get('dur', '')),
                count_path=json.dumps(f"/go/{w['id']}/"), count_title=json.dumps(w['title'], ensure_ascii=False)))
    if os.path.isdir(wdir):
        for name in os.listdir(wdir):
            if name not in keep:
                shutil.rmtree(os.path.join(wdir, name))


def build():
    cfg = jload(CONFIG)
    origin = jload(SITES)['origin'].rstrip('/')
    state = jload(STATE, {})
    first_run = not state
    found = scan(cfg)
    items = items_from(cfg, found, origin)
    t = now()
    report = []
    for w in items:
        s = state.get(w['id'])
        if s is None:
            if first_run:
                c, u = git_dates(w['_files'])
                s = {'createdAt': c or t, 'updatedAt': u or t, 'hash': w['_hash']}
            else:
                s = {'createdAt': t, 'updatedAt': t, 'hash': w['_hash'], 'announce': True, 'note': '새로 공개'}
                report.append(f"새로 공개: {w['id']}")
            state[w['id']] = s
        elif s['hash'] != w['_hash']:
            s.update(updatedAt=t, hash=w['_hash'])
            s.pop('announce', None); s.pop('note', None)
            report.append(f"수정: {w['id']}")
    ids = {w['id'] for w in items}
    for gone in [k for k in state if k not in ids]:
        report.append(f"목록에서 빠짐(비공개·삭제): {gone}")
        del state[gone]
    works = []
    for w in items:
        s = state[w['id']]
        row = {k: w[k] for k in ['id', 'title', 'summary', 'type']}
        row.update(createdAt=s['createdAt'], updatedAt=s['updatedAt'], url=w['url'], image=w['image'])
        if s.get('announce'):
            row['announce'] = True
            row['note'] = s.get('note', '')
        row.update(work=w['work'], kind=w['kind'])
        works.append(row)
    errs = check(works, origin)
    write_pages(items, origin)
    jsave(STATE, state)
    jsave(WORKS, {'site': origin, 'updatedAt': max(w['updatedAt'] for w in works), 'works': works})
    for r in report:
        print(r)
    if errs:
        print('문제:\n  ' + '\n  '.join(errs)); sys.exit(1)
    print(f"ok · 항목 {len(works)}개 (IP 소개 {sum(w['kind']=='intro' for w in works)}, 조각 {sum(w['kind'] not in ('intro','short') for w in works)}, 단편 {sum(w['kind']=='short' for w in works)})")


def check(works, origin):
    errs, seen = [], set()
    for w in works:
        if w['id'] in seen or not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', w['id']):
            errs.append(f"id 문제: {w['id']}")
        seen.add(w['id'])
        if w['type'] not in ('video', 'image', 'text'):
            errs.append(f"{w['id']}: type")
        for k in ['url', 'image']:
            if not w[k].startswith(origin + '/'):
                errs.append(f"{w['id']}: {k} 절대 주소 아님")
        img = os.path.join(PUB, w['image'][len(origin) + 1:])
        if not os.path.exists(img):
            errs.append(f"{w['id']}: 이미지 없음 {w['image']}")
    return errs


def set_flag(wid, announce=None, bump=True):
    state = jload(STATE, {})
    if wid not in state:
        sys.exit(f'없는 id: {wid}')
    s = state[wid]
    if bump:
        s['updatedAt'] = now()
    if announce:
        s['announce'] = True; s['note'] = announce
    else:
        s.pop('announce', None); s.pop('note', None)
    jsave(STATE, state)
    doc = jload(WORKS)
    for w in doc['works']:
        if w['id'] == wid:
            w['updatedAt'] = s['updatedAt']
            w.pop('announce', None); w.pop('note', None)
            if announce:
                rest = {k: w.pop(k) for k in ['work', 'kind']}
                w['announce'] = True; w['note'] = announce
                w.update(rest)
    doc['updatedAt'] = max(w['updatedAt'] for w in doc['works'])
    jsave(WORKS, doc)
    print(f"{wid}: updatedAt={s['updatedAt']}" + (f" · announce: {announce}" if announce else ' · announce 없음'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('build')
    t = sub.add_parser('touch'); t.add_argument('id'); t.add_argument('--announce')
    q = sub.add_parser('quiet'); q.add_argument('id')
    a = ap.parse_args()
    if a.cmd == 'build':
        build()
    elif a.cmd == 'touch':
        set_flag(a.id, a.announce, True)
    else:
        set_flag(a.id, None, False)
