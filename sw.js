/* 우리집 가계부 — service worker (v20261213o)
   · 정적 파일(아이콘·매니페스트)만 캐시합니다.
   · 화면(HTML)은 네트워크 우선 → 4초 안에 못 받으면 캐시로 엽니다.
     HTML 요청은 cache:'no-store' 로 보내 브라우저 HTTP 캐시(GitHub Pages 10분)를
     건너뛰고 항상 서버의 최신 index.html 을 받습니다(새 버전 즉시 반영).
   · Apps Script API(script.google.com)와 글꼴 CDN 등 바깥 요청은 절대 캐시하지 않고
     그대로 내보냅니다. 가계부 데이터는 항상 서버에서 새로 받습니다. */
var VERSION = '20261213o';
var CACHE = 'ledger-' + VERSION;
var CORE = [
  './',
  './index.html',
  './manifest.webmanifest',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/icon-maskable-512.png',
  './icons/apple-touch-icon-180.png',
  './icons/favicon.svg'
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
