/* Service worker – chỉ lưu "vỏ" ứng dụng để mở nhanh/ngoại tuyến.
   KHÔNG BAO GIỜ lưu số đo (official.json, VNDMS, Open-Meteo): luôn lấy từ mạng.
   Khi ngoại tuyến, trang dùng số đo nhúng kèm giờ đo; số đo > 24 giờ tự bị ẩn. */
const VER = "kl-shell-v2";
const SHELL = ["./", "./index.html", "./manifest.webmanifest", "./icons/icon-192.png", "./icons/icon-512.png"];
const LIBS = ["unpkg.com", "cdn.jsdelivr.net"];
self.addEventListener("install", e => { e.waitUntil(caches.open(VER).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VER).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener("fetch", e => {
  const req = e.request; if (req.method !== "GET") return;
  const u = new URL(req.url);
  if (u.pathname.endsWith("official.json") || u.hostname.includes("vndms") || u.hostname.includes("open-meteo")) return; // số đo: chỉ mạng
  if (u.origin === location.origin && (req.mode === "navigate" || u.pathname.endsWith(".html") || u.pathname.endsWith("/"))) {
    // trang chính: mạng trước (để có số đo nhúng mới nhất), lỗi mạng mới dùng bản lưu
    e.respondWith(fetch(req).then(r => { const c = r.clone(); caches.open(VER).then(x => x.put("./index.html", c)); return r; })
      .catch(() => caches.match("./index.html")));
    return;
  }
  if (u.origin === location.origin || LIBS.some(h => u.hostname === h)) {
    e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(r => { if (r.ok) { const c = r.clone(); caches.open(VER).then(x => x.put(req, c)); } return r; })));
  }
});
self.addEventListener("notificationclick", e => { e.notification.close(); e.waitUntil(self.clients.matchAll({ type: "window" }).then(cs => cs.length ? cs[0].focus() : self.clients.openWindow("./index.html"))); });
