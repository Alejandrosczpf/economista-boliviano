// Economista Boliviano como aplicación instalable: modo sin internet.
// Regla: primero la red (los datos cambian cada día); si no hay conexión, lo último que se guardó.
// Así nunca se muestra un dato viejo si hay internet, y sin internet la aplicación igual abre.
const CACHE = 'eb-v1';
const BASICOS = ['./', 'index.html', 'manifest.webmanifest', 'iconos/icono-192.png', 'iconos/icono-512.png',
  'episodios.json', 'historico.json', 'hilos.json', 'mundo.json', 'novedades.json', 'juicio.json', 'laboratorio.json'];

self.addEventListener('install', ev => {
  // si alguno no está, se guardan los demás: la instalación no falla por un archivo
  ev.waitUntil(caches.open(CACHE).then(c => Promise.all(BASICOS.map(u => c.add(u).catch(() => null))))
    .then(() => self.skipWaiting()));
});

self.addEventListener('activate', ev => {
  ev.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', ev => {
  const req = ev.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== self.location.origin) return;   // lo de afuera, como siempre
  ev.respondWith(
    fetch(req).then(r => {
      if (r && r.ok && r.type === 'basic') { const copia = r.clone(); caches.open(CACHE).then(c => c.put(req, copia)); }
      return r;
    }).catch(() => caches.match(req, {ignoreSearch: true})
      .then(r => r || (req.mode === 'navigate' ? caches.match('index.html') : Response.error())))
  );
});
