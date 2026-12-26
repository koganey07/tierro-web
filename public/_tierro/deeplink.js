/* 공유 주소(/w/<id>/)에서 넘어올 때: #<탭>/<조각> 이면 그 탭을 열고 해당 에피소드·웹툰·영상으로 바로 이동 */
(function () {
  var m = (location.hash || '').match(/^#([\w-]+)\/([\w.-]+)$/);
  if (!m) return;
  var tab = m[1], key = m[2];
  var vis = function (e) { return !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length); };
  function find() {
    var bs = document.querySelectorAll('button[data-n="' + key + '"],button[data-k="' + key + '"]');
    for (var i = 0; i < bs.length; i++) if (vis(bs[i]) && !bs[i].disabled && !bs[i].closest('nav,header,.tabs,[role=tablist]')) return { b: bs[i] };
    var vs = document.querySelectorAll('video');
    for (var j = 0; j < vs.length; j++) {
      var s = vs[j].getAttribute('src') || (vs[j].querySelector('source') || { getAttribute: function () { return ''; } }).getAttribute('src') || '';
      if (vis(vs[j]) && s.replace(/^.*\//, '').replace(/\.[a-z0-9]+$/i, '') === key) return { v: vs[j] };
    }
    return null;
  }
  function go(tries) {
    var t = document.querySelector('[data-tab="' + tab + '"]');
    if (t && t.getAttribute('aria-selected') !== 'true') t.click();
    setTimeout(function () {
      var f = find();
      if (f && f.b) { window.__deeplink = 'button'; f.b.scrollIntoView({ block: 'center' }); f.b.click(); }
      else if (f && f.v) {
        window.__deeplink = 'video';
        var box = (f.v.closest('.film-screen') || f.v).parentElement || f.v;
        box.scrollIntoView({ block: 'center', behavior: 'smooth' });
        box.style.transition = 'box-shadow .6s'; box.style.boxShadow = '0 0 0 4px rgba(255,200,60,.85)';
        setTimeout(function () { box.style.boxShadow = ''; }, 2400);
      } else if (tries > 0) { go(tries - 1); return; } else window.__deeplink = 'none';
      try { history.replaceState(null, '', location.pathname + '#' + tab); } catch (e) {}
    }, 350);
  }
  if (document.readyState === 'complete') go(6); else addEventListener('load', function () { go(6); });
})();
