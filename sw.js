// Önce ağ, bağlantı yoksa son kaydedilen kopya
const C='atama-1',F=['./','yazi.css','data.json','ikon-180.png','ikon-192.png'];
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(F)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==location.origin)return;const key=u.origin+u.pathname;
 if(/\.(woff2|png)$/.test(u.pathname)){e.respondWith(caches.match(key).then(r=>r||fetch(e.request).then(n=>{if(n.ok){const c=n.clone();caches.open(C).then(x=>x.put(key,c))}return n})));return}
 e.respondWith(fetch(e.request).then(n=>{if(n.ok){const c=n.clone();caches.open(C).then(x=>x.put(key,c))}return n}).catch(()=>caches.match(key).then(r=>r||Response.error())))});
