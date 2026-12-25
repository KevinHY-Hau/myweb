/* Service worker: lets the game open offline. Version changes on every build so updates reach players. */
const VERSION = '761c114058', PREFIX = 'bricks-', CACHE = PREFIX + VERSION;
const CORE = ['./', 'index.html', 'three.module.min.js', 'addons/environments/RoomEnvironment.js', 'manifest.json', 'icons/icon-192.png', 'icons/icon-512.png', 'icons/apple-touch-icon.png', '../style.css'];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => Promise.all(CORE.map(u => c.add(u).catch(() => {})))).then(() => self.skipWaiting())); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith(PREFIX) && k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', e => {
  const req = e.request; if (req.method !== 'GET') return;
  const url = new URL(req.url); if (url.origin !== location.origin || url.pathname.startsWith('/api/')) return;
  const nav = req.mode === 'navigate';   // network first for everything (page, nav.js, style.css) so site updates always show; the saved copy is only for offline
  e.respondWith((nav ? fetch(req) : fetch(req, { cache: 'no-cache' })).then(r => { if (r.ok) { const cp = r.clone(); caches.open(CACHE).then(c => c.put(req, cp)); } return r; })
    .catch(() => caches.match(req, { ignoreSearch: nav }).then(m => m || (nav ? caches.match('index.html').then(x => x || caches.match('./')) : undefined))));
});
