/* 홈페이지 방문 기록 — TapeVault 관리자 대시보드 "방문 분석 › 베테랑아이티"에서 본다.
 * 무엇을: 본 섹션, 머문 시간, 스크롤, 주요 클릭(문의 전송·메일·외부 사이트), 유입 경로(검색 사이트, 광고 gclid·utm).
 * 무엇을 안 하나: 쿠키를 만들지 않고, IP·이름·연락처·문의 내용 등 입력값을 보내지 않는다. 방문자 번호는 이 브라우저에 만든 무작위 값.
 * 유럽 시간대 방문자는 동의 절차가 없으므로 보내지 않는다.
 * 보내는 곳: TapeVault Worker POST /t (navigator.sendBeacon, 본문 text/plain JSON). Worker 가 보낸 사이트 주소로 베테랑아이티 기록임을 구분한다. */
(function () {
  var URL_T = 'https://support-mail.daniel-sanam.workers.dev/t';
  function ls(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } }
  function ss(k, v) { try { if (v === undefined) return sessionStorage.getItem(k); sessionStorage.setItem(k, v); } catch (e) { return null; } }
  function rid() {
    var a = new Uint8Array(12);
    try { crypto.getRandomValues(a); } catch (e) { for (var i = 0; i < a.length; i++) a[i] = Math.random() * 256; }
    return Array.prototype.map.call(a, function (b) { return ('0' + b.toString(16)).slice(-2); }).join('');
  }
  function allowed() {
    if (ls('vit-notrack') === '1') return false;   // 내 방문은 빼기: 주소 끝에 ?notrack=1 을 붙여 한 번 열면 이 브라우저는 세지 않는다
    try {
      var tz = Intl.DateTimeFormat().resolvedOptions().timeZone || '';
      return !!tz && !/^(Europe\/|Atlantic\/(Reykjavik|Canary|Madeira|Azores|Faroe)|Arctic\/)/.test(tz);
    } catch (e) { return false; }
  }
  var q = new URLSearchParams(location.search);
  if (q.get('notrack') === '1') ls('vit-notrack', '1');
  if (q.get('notrack') === '0') { try { localStorage.removeItem('vit-notrack'); } catch (e) {} }
  if (!allowed()) { window.vitTrack = function () {}; return; }

  // 광고 꼬리표는 주소의 ?… 뒤에 오지만, 광고 주소를 #library 처럼 걸면 #library?n_media=… 로 # 뒤에 붙기도 한다 → 둘 다 본다
  var hq = location.hash.indexOf('?') >= 0 ? new URLSearchParams(location.hash.slice(location.hash.indexOf('?') + 1)) : null;
  function qp(k) { return q.get(k) || (hq && hq.get(k)) || ''; }
  // 네이버 검색광고: '자동 추적 URL 파라미터'를 켜면 n_media·n_keyword 등이 붙는다. NaPm 의 tr=sa 도 검색광고 표시
  var naver = !!(qp('n_media') || qp('n_keyword') || qp('n_ad') || qp('n_ad_group') || /(^|\|)tr=sa(\||$)/.test(qp('NaPm')));
  var google = !!(qp('gclid') || qp('gbraid') || qp('wbraid'));

  // 유입 정보: 이번 방문(세션)의 첫 페이지에서 정하고, 광고·캠페인 표시가 있으면 새 유입으로 덮어쓴다.
  var src, tagged = google || naver || !!(qp('utm_source') || qp('utm_medium') || qp('utm_campaign'));
  try { src = tagged ? null : JSON.parse(ss('vit-src') || 'null'); } catch (e) { src = null; }
  if (!src) {
    var ref = '';
    try { var h = new URL(document.referrer).hostname; if (h && !/(^|\.)veteranit\.co\.kr$|^localhost$/.test(h)) ref = h; } catch (e) {}
    var um = qp('utm_medium').toLowerCase();
    src = {
      r: ref, us: qp('utm_source'), um: qp('utm_medium'), uc: qp('utm_campaign'),
      ad: google || naver || /^(cpc|ppc|paid|paidsearch|paid_search|display|cpm)$/.test(um),
    };
    if (naver) {   // 대시보드 유입 경로에 'naver / 검색광고', 캠페인 칸에 검색 키워드
      if (!src.us) src.us = 'naver';
      if (!src.um) src.um = '검색광고';
      if (!src.uc && qp('n_keyword')) src.uc = '키워드: ' + qp('n_keyword').slice(0, 100);
    }
    ss('vit-src', JSON.stringify(src));
  }

  function ids() {
    var v = ls('vit-vid'); if (!v) { v = rid(); ls('vit-vid', v); }
    var s = ss('vit-sid'); if (!s) { s = rid(); ss('vit-sid', s); }
    return { v: v, s: s };
  }
  function send(kind, extra) {
    var id = ids(), e = {
      k: kind, v: id.v, s: id.s, p: location.pathname + (extra && extra.hash ? extra.hash : ''),
      r: src.r, us: src.us, um: src.um, uc: src.uc, ad: src.ad,
      l: (document.documentElement.lang || '').slice(0, 5), d: /Mobi|Android|iPhone|iPad/i.test(navigator.userAgent) ? 'mobile' : 'desktop',
    };
    if (extra) for (var k in extra) if (k !== 'hash') e[k] = extra[k];
    var body = JSON.stringify(e);
    try {
      if (navigator.sendBeacon && navigator.sendBeacon(URL_T, new Blob([body], { type: 'text/plain' }))) return;
    } catch (err) {}
    try { fetch(URL_T, { method: 'POST', body: body, keepalive: true, mode: 'cors', credentials: 'omit', headers: { 'Content-Type': 'text/plain' } }); } catch (err) {}
  }
  // 페이지 안에서 직접 부른다: 문의 폼이 실제로 접수되면 vitTrack('contact_submit')
  window.vitTrack = function (x) { if (x) send('click', { x: String(x).slice(0, 60) }); };

  send('view');

  // ── 섹션을 실제로 본 경우: 섹션이 화면 한가운데(세로 40~60% 띠)에 들어왔을 때. 화면보다 긴 섹션도 센다 ──
  var seen = {};
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (list) {
      list.forEach(function (en) {
        var id = en.target.id;
        if (en.isIntersecting && !seen[id]) { seen[id] = 1; send('view', { hash: '#' + id }); }
      });
    }, { rootMargin: '-40% 0px -40% 0px', threshold: 0 });
    ['about', 'products', 'library', 'solution', 'software', 'tapevault', 'delivery', 'contact'].forEach(function (id) {
      var el = document.getElementById(id); if (el) io.observe(el);
    });
  }

  // ── 머문 시간(화면에 보이던 시간)·스크롤 ──
  var shown = document.visibilityState === 'visible' ? Date.now() : 0, total = 0, maxScroll = 0, left = false;
  function scrollPct() {
    var d = document.documentElement, h = Math.max(1, d.scrollHeight - window.innerHeight);
    return Math.min(100, Math.round(((window.scrollY || d.scrollTop) / h) * 100));
  }
  window.addEventListener('scroll', function () { var p = scrollPct(); if (p > maxScroll) maxScroll = p; }, { passive: true });
  document.addEventListener('visibilitychange', function () {
    if (document.visibilityState === 'hidden') { if (shown) { total += Date.now() - shown; shown = 0; } leave(); }
    else { shown = Date.now(); left = false; }
  });
  window.addEventListener('pagehide', function () { if (shown) { total += Date.now() - shown; shown = 0; } leave(); });
  function leave() { if (left) return; left = true; send('leave', { t: total, sc: Math.max(maxScroll, scrollPct()) }); }

  // ── 주요 클릭 ──
  function what(el) {
    if (el.getAttribute('data-track')) return el.getAttribute('data-track');
    var href = el.getAttribute('href') || '';
    if (!href) return '';
    if (/^mailto:/i.test(href)) return 'contact_mail';
    if (/^tel:/i.test(href)) return 'contact_tel';
    if (href === '#contact') return 'contact_cta';
    var u; try { u = new URL(href, location.href); } catch (e) { return ''; }
    if (u.hostname && u.hostname !== location.hostname && /^https?:$/.test(u.protocol)) return 'out_' + u.hostname.replace(/^www\./, '');
    return '';
  }
  document.addEventListener('click', function (e) {
    var el = e.target && e.target.closest ? e.target.closest('a,button,[data-track]') : null;
    if (!el) return;
    var x = what(el);
    if (x) send('click', { x: x });
  }, true);
})();
