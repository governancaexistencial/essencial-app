// Essencial GF: funciona sem internet. Busca a versão nova primeiro; sem rede, usa a cópia guardada.
// Só guarda os arquivos do app (página, ícones e bibliotecas); nunca as funções do servidor nem dados.
const C = "essencial-gf-v1";
const BASE = ["/gf/", "/gf/manifest.webmanifest", "/gf/icon-192.png", "/gf/icon-512.png", "/gf/apple-touch-icon.png"];
self.addEventListener("install", e => { e.waitUntil(caches.open(C).then(c => c.addAll(BASE))); self.skipWaiting(); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(k => Promise.all(k.filter(x => x.startsWith("essencial-gf") && x !== C).map(x => caches.delete(x))))); self.clients.claim(); });
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.pathname.startsWith("/.netlify/")) return;
  const meu = u.origin === location.origin && u.pathname.startsWith("/gf/");
  const lib = /^(cdnjs\.cloudflare\.com|fonts\.(googleapis|gstatic)\.com)$/.test(u.hostname);
  if (!meu && !lib) return;
  e.respondWith(fetch(e.request).then(r => { if (r.ok || r.type === "opaque") { const cp = r.clone(); caches.open(C).then(c => c.put(e.request, cp)); } return r; })
    .catch(() => caches.match(e.request).then(m => m || (meu ? caches.match("/gf/") : Response.error()))));
});
