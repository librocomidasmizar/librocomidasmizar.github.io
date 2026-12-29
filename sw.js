/* Libro de comidas: trabajador de fondo.
   - Con conexión, la página se pide siempre al servidor (nunca se abre una versión antigua).
   - Sin conexión, o si la red tarda, se usa la copia guardada en el dispositivo.
   - No recibe ni muestra notificaciones. */
const CAJA = "libro-1";
const FB = "https://www.gstatic.com/firebasejs/10.12.2/";
const BASE = ["./", "manifest.json", "icon-192.png", "apple-touch-icon.png", "palabras.js", FB + "firebase-app.js", FB + "firebase-auth.js", FB + "firebase-firestore.js"];
const FIJOS = ["https://www.gstatic.com/firebasejs/", "https://fonts.gstatic.com/", "https://cdnjs.cloudflare.com/"]; // direcciones con versión: no cambian
const INICIO = new URL("./", self.location).pathname;

self.addEventListener("install", e => {
  self.skipWaiting();
  e.waitUntil(caches.open(CAJA).then(c => Promise.allSettled(BASE.map(u => c.add(new Request(u, {cache: "no-cache"}))))));
});
self.addEventListener("activate", e => e.waitUntil(
  caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith("libro-") && k !== CAJA).map(k => caches.delete(k)))).then(() => self.clients.claim())
));

async function pagina(req){
  const caja = await caches.open(CAJA), copia = await caja.match("./");
  const red = fetch(req.url, {cache: "no-cache", credentials: "same-origin"}).then(r => { if (r.ok) caja.put("./", r.clone()); return r; });
  if (!copia) return red;
  const espera = new Promise(res => setTimeout(() => res(null), 4000));
  try { return (await Promise.race([red, espera])) || copia; } catch(e){ return copia; } finally { red.catch(() => {}); }
}
async function guardado(req){ // primero la copia
  const caja = await caches.open(CAJA), copia = await caja.match(req); if (copia) return copia;
  const r = await fetch(req); if (r.ok || r.type === "opaque") caja.put(req, r.clone()); return r;
}
async function alDia(req){ // la copia al momento, y se renueva por detrás
  const caja = await caches.open(CAJA), copia = await caja.match(req);
  const red = fetch(req).then(r => { if (r.ok || r.type === "opaque") caja.put(req, r.clone()); return r; });
  if (copia){ red.catch(() => {}); return copia; }
  return red;
}
self.addEventListener("fetch", e => {
  const r = e.request; if (r.method !== "GET") return;
  const u = new URL(r.url), casa = u.origin === self.location.origin;
  if (r.mode === "navigate"){ if (casa && (u.pathname === INICIO || u.pathname === INICIO + "index.html")) e.respondWith(pagina(r)); return; }
  if (FIJOS.some(x => r.url.startsWith(x))){ e.respondWith(guardado(r)); return; }
  if (u.origin === "https://fonts.googleapis.com"){ e.respondWith(alDia(r)); return; }
  if (casa && !u.search && /\/(manifest\.json|palabras\.js|[\w-]+\.png)$/.test(u.pathname) && !u.pathname.includes("/kit-del-adscrito/")) e.respondWith(alDia(r));
});
