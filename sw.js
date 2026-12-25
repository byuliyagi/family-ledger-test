/* 우리집 가계부 — service worker (v20261225a)
   · 정적 파일(아이콘·매니페스트)만 캐시합니다.
   · 화면(HTML)은 네트워크 우선 → 4초 안에 못 받으면 캐시로 엽니다.
     HTML 요청은 cache:'no-store' 로 보내 브라우저 HTTP 캐시(GitHub Pages 10분)를
     건너뛰고 항상 서버의 최신 index.html 을 받습니다(새 버전 즉시 반영).
   · Apps Script API(script.google.com)와 글꼴 CDN 등 바깥 요청은 절대 캐시하지 않고
     그대로 내보냅니다. 가계부 데이터는 항상 서버에서 새로 받습니다.
   · v20261219d: 요약 탭 ✨ AI 한 줄 코멘트 카드(Step 3-1) 추가에 맞춰 캐시 버전만 올림.
   · v20261219e: 입력(+) 화면 🧾 영수증·캡처로 자동 채우기(Step 3-2) 추가에 맞춰 캐시 버전만 올림.
   · v20261220a: 앱 아이콘 교체(말린 꼬리 돼지 + 골드 림라이트)에 맞춰 아이콘·매니페스트 ?v= 갱신 및 캐시 버전 올림.
   · v20261222a: 저장 중복 안내 때 기존 행을 화면·캐시에 바로 동기화하고 확인 창 뒤 서버 기준으로 재동기화(중복 시 1건만 보이던 문제 수정).
   · v20261223a: 카드 결제일·월 목표 실적 설정을 서버(Apps Script 속성 CARD_BILLING_JSON)와 동기화 — 홈 화면 앱을 다시 설치하거나 다른 기기에서 열어도 유지.
   · v20261225a: 달력 탭 날짜별 내역·내역 탭 최신순을 금액순/행순 대신 결제 승인 시각(HH:MM) 최신순으로 통일(카드 종류 무관). */
var VERSION = '20261225a';
var CACHE = 'ledger-' + VERSION;
var CORE = [
  './',
  './index.html',
  './manifest.webmanifest?v=20261220a',
  './icons/icon-192.png?v=20261220a',
  './icons/icon-512.png?v=20261220a',
  './icons/icon-maskable-512.png?v=20261220a',
  './icons/apple-touch-icon-180.png?v=20261220a',
  './icons/favicon.svg?v=20261220a'
];

/* HTML(화면) 요청을 서버에서 새로 받습니다 — 브라우저 HTTP 캐시를 건너뜁니다.
   cache:'no-store' 를 받지 못하는 브라우저에서는 그냥 평범하게 요청합니다. */
function freshFetch(req) {
  try { return fetch(req, { cache: 'no-store' }); }
  catch (e) { return fetch(req); }
}

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(CACHE).then(function (c) {
      return Promise.all(CORE.map(function (u) {
        return c.add(new Request(u, { cache: 'reload' })).catch(function () {});
      }));
    }).then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.map(function (k) {
        if (k.indexOf('ledger-') === 0 && k !== CACHE) return caches.delete(k);
        return null;
      }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener('fetch', function (event) {
  var req = event.request;
  if (req.method !== 'GET') return;

  var url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return;   // API·CDN 은 손대지 않음
  if (url.pathname.indexOf('/icons/') < 0 && url.pathname.indexOf('manifest.webmanifest') < 0 &&
      req.mode !== 'navigate') return;               // 그 밖의 요청도 그대로 통과

  // 화면: 네트워크 우선(4초) → 캐시
  if (req.mode === 'navigate') {
    event.respondWith(
      new Promise(function (resolve) {
        var settled = false;
        var timer = setTimeout(function () {
          if (settled) return;
          settled = true;
          caches.match('./index.html').then(function (c) { resolve(c || freshFetch(req)); });
        }, 4000);
        freshFetch(req).then(function (res) {
          if (settled) return;
          settled = true;
          clearTimeout(timer);
          if (res && res.ok) {
            var copy = res.clone();
            caches.open(CACHE).then(function (c) { c.put('./index.html', copy); }).catch(function () {});
          }
          resolve(res);
        }).catch(function () {
          if (settled) return;
          settled = true;
          clearTimeout(timer);
          caches.match('./index.html').then(function (c) {
            resolve(c || new Response('오프라인 상태예요. 연결한 뒤 다시 열어 주세요.',
              { headers: { 'Content-Type': 'text/plain; charset=utf-8' } }));
          });
        });
      })
    );
    return;
  }

  // 아이콘·매니페스트: 캐시 우선 → 없으면 네트워크
  event.respondWith(
    caches.match(req).then(function (hit) {
      if (hit) return hit;
      return fetch(req).then(function (res) {
        if (res && res.ok) {
          var copy = res.clone();
          caches.open(CACHE).then(function (c) { c.put(req, copy); }).catch(function () {});
        }
        return res;
      });
    })
  );
});

/* ── Web Push + 홈 화면 앱 아이콘 숫자 배지 (2026-12-19, v20261219b) ──────
   Edge Function(ledger-push) 가 보내는 payload: { title, body, badgeCount, url }
   · iOS 홈 화면 앱은 push 이벤트 안에서 showNotification() 을 반드시 불러야
     알림이 표시됩니다. 이벤트 핸들러 안에서 바로 호출합니다.
   · 지원 기기에서는 navigator.setAppBadge(badgeCount) 로 앱 아이콘 숫자를 올립니다.
   · 알림을 누르면 알림을 닫고, 이미 열려 있는 가계부 창을 앞으로 가져오거나
     새 창을 엽니다. 그리고 clearAppBadge() 로 숫자를 지웁니다(앱을 열면 화면 쪽
     clearBadge_ 가 서버의 unread_count 도 0으로 맞춥니다). */
self.addEventListener('push', function (event) {
  var payload = { title: '💳 꿀복이 가계부', body: '', badgeCount: 0, url: './' };
  try {
    if (event.data) {
      var parsed = event.data.json();
      if (parsed && typeof parsed === 'object') {
        payload.title = parsed.title || payload.title;
        payload.body = parsed.body || '';
        payload.badgeCount = Number(parsed.badgeCount || 0) || 0;
        payload.url = parsed.url || './';
      }
    }
  } catch (e) {
    try { if (event.data) payload.body = event.data.text() || ''; } catch (e2) {}
  }

  var tasks = [];
  try {
    if (payload.badgeCount > 0 && self.navigator && self.navigator.setAppBadge) {
      var bp = self.navigator.setAppBadge(payload.badgeCount);
      if (bp && bp.catch) bp.catch(function () {});
      tasks.push(bp);
    }
  } catch (e) {}

  try {
    var np = self.registration.showNotification(payload.title, {
      body: payload.body,
      icon: './icons/icon-192.png',
      badge: './icons/icon-192.png',
      data: { url: payload.url }
    });
    if (np && np.catch) np.catch(function () {});
    tasks.push(np);
  } catch (e) {}

  event.waitUntil(Promise.all(tasks).catch(function () {}));
});

self.addEventListener('notificationclick', function (event) {
  try { event.notification.close(); } catch (e) {}
  var target = './';
  try { target = (event.notification.data && event.notification.data.url) || './'; } catch (e) {}

  var work = (async function () {
    try {
      if (self.navigator && self.navigator.clearAppBadge) await self.navigator.clearAppBadge();
    } catch (e) {}
    try {
      var winList = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
      for (var i = 0; i < winList.length; i++) {
        var w = winList[i];
        if (w.url && w.url.indexOf(self.registration.scope) === 0) {
          try { await w.focus(); return w; } catch (e) {}
        }
      }
    } catch (e) {}
    try {
      var u = new URL(target, self.registration.scope).href;
      if (self.clients.openWindow) return await self.clients.openWindow(u);
    } catch (e) {}
    return null;
  })();
  event.waitUntil(work);
});
