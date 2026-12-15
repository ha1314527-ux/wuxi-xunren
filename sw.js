/* 雾溪档案 PWA service worker
   策略:network-first。HTML 永远先走网络,拿到新版立即用并更新缓存;
   离线时才用缓存的应用壳。接口/云端请求不缓存。
   之前安卓 WebView 缓存旧页吃过亏,这里绝不 cache-first。 */
var CACHE = "wuxi-shell-v1";
var SHELL = [
  "/wuxi-xunren/",
  "/wuxi-xunren/index.html",
  "/wuxi-xunren/manifest.webmanifest",
];

self.addEventListener("install", function (e) {
  e.waitUntil(
    caches.open(CACHE).then(function (c) {
      return c.addAll(SHELL).catch(function () {});
    }).then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener("activate", function (e) {
  e.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.map(function (k) {
        return k === CACHE ? null : caches.delete(k);
      }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener("fetch", function (e) {
  var req = e.request;
  if (req.method !== "GET") return;
  var url;
  try { url = new URL(req.url); } catch (err) { return; }
  /* 只处理本站同源静态资源;Supabase/接口/第三方一律直连网络,不缓存 */
  if (url.origin !== self.location.origin) return;
  if (url.pathname.indexOf("/wuxi-xunren/") !== 0) return;

  e.respondWith(
    fetch(req).then(function (res) {
      if (res && res.ok) {
        var copy = res.clone();
        caches.open(CACHE).then(function (c) { c.put(req, copy); }).catch(function () {});
      }
      return res;
    }).catch(function () {
      return caches.match(req, { ignoreSearch: true }).then(function (hit) {
        if (hit) return hit;
        if (req.mode === "navigate") return caches.match("/wuxi-xunren/index.html");
        return Response.error();
      });
    })
  );
});
