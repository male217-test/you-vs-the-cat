/* Lets the game open without a connection. Match data from ESPN is never stored here. */
const V='yvc-056bb515',FILES=['./','index.html','data.json','manifest.webmanifest','icon-180.png','icon-512.png'];
self.addEventListener('install',e=>e.waitUntil(caches.open(V).then(c=>c.addAll(FILES)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('yvc-')&&x!==V&&x!=='yvc-fonts').map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{
 const u=new URL(e.request.url);if(e.request.method!=='GET')return;
 if(/^fonts\.(googleapis|gstatic)\.com$/.test(u.hostname))return e.respondWith(caches.open('yvc-fonts').then(async c=>await c.match(e.request)||fetch(e.request).then(r=>{if(r.ok)c.put(e.request,r.clone());return r})));
 if(u.origin!==location.origin)return;
 const key=e.request.mode==='navigate'?'./':u.origin+u.pathname;
 e.respondWith(caches.open(V).then(async c=>{try{const r=await fetch(e.request,{cache:'no-cache',signal:AbortSignal.timeout?.(6000)});if(r.ok)c.put(key,r.clone());return r}catch(x){return await c.match(key)||Response.error()}}))});
