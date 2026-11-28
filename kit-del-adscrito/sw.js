// El Kit se ha mudado a https://kit-adscrito-mizar.github.io/ : este service worker se borra a sí mismo.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil((async () => {
  for (const k of await caches.keys()) if (k.startsWith('kit-')) await caches.delete(k);
  await self.registration.unregister();
  for (const c of await self.clients.matchAll({ type: 'window' })) c.navigate('https://kit-adscrito-mizar.github.io/');
})()));
