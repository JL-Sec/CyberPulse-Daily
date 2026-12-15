// Restrict caching to public CyberPulse pages under this Pages project.
const root = self.registration.scope;
const cacheName = 'cyberpulse:' + root;
const home = root + 'index.html';
const assets = ['manifest.webmanifest', 'icons/pulse-180.png', 'icons/pulse-192.png',
  'icons/pulse-512.png'].map(path => root + path);

function pageKey(url) {
  if (!url.startsWith(root)) return null;
  let path = url.slice(root.length).split(/[?#]/)[0];
  if (!path || path === 'breaches/') path += 'index.html';
  return /^(index|breaches\/[a-z0-9-]+|digests\/\d{4}\/\d{2}\/\d{4}-\d\d-\d\d(?:-story-[1-5])?)\.html$/.test(path)
    ? root + path : null;
}

async function download(key) {
  const response = await fetch(key, {cache: 'no-cache', redirect: 'error'});
  if (response.ok && (assets.includes(key) ||
      response.headers.get('Content-Type')?.includes('text/html'))) {
    try {
      const cache = await caches.open(cacheName);
      await cache.put(key, response.clone());
    } catch { /* Storage may be unavailable. Keep online reading working. */ }
  }
  return response;
}

self.addEventListener('install', event => {
  event.waitUntil(Promise.all([home, root + 'breaches/index.html', ...assets].map(download))
    .then(() => self.skipWaiting()));
});
self.addEventListener('activate', event => event.waitUntil(self.clients.claim()));

self.addEventListener('message', event => {
  const key = typeof event.data === 'string' && pageKey(event.data);
  if (key) event.waitUntil(download(key).catch(() => {}));
});

async function read(key) {
  let response;
  try {
    response = await download(key);
    if (response.status < 500) return response;
  } catch { /* Try the saved version below. */ }
  const saved = await caches.match(key, {cacheName}).catch(() => null);
  if (saved && assets.includes(key)) return saved;
  if (saved) {
    const html = (await saved.text()).replace('id="offline" hidden', 'id="offline" data-saved');
    return new Response(html, {headers: {'Content-Type':'text/html; charset=utf-8'}});
  }
  if (response) return response;
  if (assets.includes(key)) return Response.error();
  return new Response(`<!doctype html><html lang="en-GB"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Offline · CyberPulse</title><style>body{background:#090f1c;color:#eef4ff;font:17px/1.6 system-ui;margin:12vh auto;padding:24px;max-width:32em}a{color:#5eead4}</style>
    <h1>CyberPulse</h1><p>This report hasn’t been saved on this device. Open it once while online to read it offline.</p>
    <a href="${home}">Back to daily briefing</a></html>`, {status:503, headers:{'Content-Type':'text/html; charset=utf-8'}});
}

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const key = request.mode === 'navigate' ? pageKey(request.url) :
    assets.includes(request.url) && request.url;
  if (key) event.respondWith(read(key));
});
