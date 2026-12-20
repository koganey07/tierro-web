/* 티에로 작업자 모드 (Cloudflare 버전)
 * 아티팩트에서 Claude가 해 주던 두 가지를 대신합니다.
 *   claude.use('user').isOwner()   → 주소에 ?admin + 비밀번호 확인
 *   claude.use('artifact').publish → 공개 설정을 /api/state 로 보내 GitHub에 저장
 * 페이지 코드는 아티팩트와 똑같이 두고, 이 파일만 앞에 붙입니다.
 */
(function () {
  if (window.claude) return; // 진짜 아티팩트 안에서는 아무것도 하지 않음
  var KEY = 'tierro-admin';
  var RE = /<script id="pub-state" type="application\/json">([\s\S]*?)<\/script>/;
  var pw = null;
  try { pw = sessionStorage.getItem(KEY); } catch (e) {}
  var wantAdmin = /[?&]admin\b/.test(location.search);
  if (!wantAdmin && !pw) return; // 일반 방문자: 아무 요청도 하지 않음

  function api(path, body) {
    return fetch('/api/' + path, {
      method: 'POST',
      headers: { 'content-type': 'application/json', 'x-admin-password': pw || '' },
      body: JSON.stringify(body || {}),
      cache: 'no-store'
    });
  }

  function ask(note, infoOnly) {
    return new Promise(function (done) {
      var wrap = document.createElement('div');
      wrap.setAttribute('role', 'dialog');
      wrap.setAttribute('aria-label', '작업자 로그인');
      wrap.style.cssText = 'position:fixed;inset:0;z-index:9999;display:grid;place-items:center;background:rgba(16,18,24,.45);padding:20px';
      wrap.innerHTML =
        '<form style="width:min(340px,100%);background:#fff;color:#101218;border-radius:18px;padding:22px;box-shadow:0 24px 60px -20px rgba(0,0,0,.5);font:15px/1.6 \'IBM Plex Sans KR\',sans-serif;display:grid;gap:12px">' +
        '<b style="font-size:1.05rem">작업자 · Owner</b>' +
        '<span style="font-size:.85rem;color:#5F6573">' + (note || '작업자 비밀번호를 입력해 주세요.') + '</span>' +
        '<input type="password" autocomplete="current-password" required style="font:inherit;padding:10px 12px;border:1px solid rgba(16,18,24,.2);border-radius:10px">' +
        '<div style="display:flex;gap:8px;justify-content:flex-end">' +
        '<button type="button" data-x style="font:inherit;cursor:pointer;padding:8px 14px;border-radius:999px;border:1px solid rgba(16,18,24,.2);background:transparent">닫기</button>' +
        '<button style="font:inherit;cursor:pointer;padding:8px 16px;border-radius:999px;border:0;background:#101218;color:#F4F6F9;font-weight:600">들어가기</button>' +
        '</div></form>';
      var form = wrap.querySelector('form'), input = wrap.querySelector('input');
      if (infoOnly) { input.remove(); form.querySelector('button:not([data-x])').remove(); }
      function end(v) { wrap.remove(); done(v); }
      form.addEventListener('submit', function (e) { e.preventDefault(); end(input.value); });
      wrap.querySelector('[data-x]').addEventListener('click', function () { end(null); });
      (document.body || document.documentElement).appendChild(wrap);
      setTimeout(function () { if (!infoOnly) input.focus(); }, 30);
    });
  }

  function forget() { pw = null; try { sessionStorage.removeItem(KEY); } catch (e) {} }

  async function login() {
    var note = null;
    for (var i = 0; i < 4; i++) {
      if (!pw) { pw = await ask(note); if (pw === null) { forget(); return false; } }
      var r;
      try { r = await api('check'); } catch (e) { forget(); return false; }
      if (r.ok) { try { sessionStorage.setItem(KEY, pw); } catch (e) {} return true; }
      forget();
      if (r.status === 503) { await ask('Cloudflare에서 작업자 비밀번호를 아직 읽지 못했어요. 설정을 확인해 주세요.', true); return false; }
      note = '비밀번호가 맞지 않아요. 다시 입력해 주세요.';
    }
    return false;
  }

  function msg(t) { var m = document.getElementById('savemsg'); if (m) m.textContent = t; }

  // 저장 뒤 새 버전이 사이트에 올라오면 새로고침
  function waitLive(want) {
    var start = Date.now();
    (function poll() {
      setTimeout(async function () {
        try {
          var t = await (await fetch(location.pathname + '?v=' + Date.now(), { cache: 'no-store' })).text();
          var m = t.match(RE);
          if (m && canon(m[1]) === want) { msg('반영됐어요'); location.reload(); return; }
        } catch (e) {}
        if (Date.now() - start > 180000) { msg('저장했어요. 잠시 뒤 새로고침하면 보여요.'); return; }
        msg('저장했어요 · 사이트에 반영하는 중…');
        poll();
      }, 5000);
    })();
  }

  function canon(text) {
    try {
      var norm = function (v) {
        if (!v || typeof v !== 'object' || Array.isArray(v)) return v;
        var a = {}; Object.keys(v).filter(function (k) { return k.charAt(0) !== '_'; }).sort().forEach(function (k) { a[k] = norm(v[k]); });
        return a;
      };
      return JSON.stringify(norm(JSON.parse(text)));
    } catch (e) { return null; }
  }

  var owner = null;
  var base = null; // 페이지를 처음 열었을 때의 상태표
  function readBase() {
    if (base === null) { var el = document.getElementById('pub-state'); base = el ? el.textContent : ''; }
    return base;
  }
  document.addEventListener('DOMContentLoaded', readBase);

  window.claude = {
    use: async function (cap) {
      if (cap === 'user') {
        return { isOwner: async function () { if (owner === null) owner = await login(); return owner; } };
      }
      if (cap === 'artifact') {
        if (!owner) return null;
        return {
          publish: async function (html) {
            var m = String(html).match(RE);
            if (!m) throw { code: 'template' };
            var r;
            try { r = await api('state', { page: location.pathname, base: readBase(), state: JSON.parse(m[1]) }); }
            catch (e) { throw { code: 'network' }; }
            if (r.status === 401) { forget(); throw { code: 'not_granted' }; }
            if (r.status === 409) { setTimeout(function () { location.reload(); }, 3500); throw { code: 'conflict' }; }
            if (!r.ok) throw { code: 'error' };
            var j = await r.json();
            setTimeout(function () { msg('저장했어요 · 사이트에 반영하는 중…'); }, 0);
            waitLive(j.state);
          }
        };
      }
      return null;
    }
  };
})();
