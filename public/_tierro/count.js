// TIERRO 방문 기록 (GoatCounter: tierro.goatcounter.com)
// 작업자 표시(/me/ 에서 켬)가 있는 브라우저와 작업자 모드(?admin)는 세지 않는다.
window.TIERRO = {
  skip: function () {
    try { return localStorage.getItem('tierro-skip') === '1' || !!sessionStorage.getItem('tierro-admin') || /[?&]admin\b/.test(location.search); } catch (e) { return false; }
  },
  count: function (path, title) {
    if (this.skip()) return Promise.resolve();
    return new Promise(function (done) {
      var s = document.createElement('script');
      s.async = true;
      s.src = 'https://gc.zgo.at/count.js';
      s.setAttribute('data-goatcounter', 'https://tierro.goatcounter.com/count');
      s.setAttribute('data-goatcounter-settings', '{"no_onload":true}');
      s.onload = function () {
        try { window.goatcounter.count({ path: path, title: title, event: false }); } catch (e) {}
        setTimeout(done, 200);
      };
      s.onerror = done;
      document.head.appendChild(s);
      setTimeout(done, 2000);
    });
  }
};
