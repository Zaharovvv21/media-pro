const CACHE='media-pro-shell-v2';
const APP_ROOT=new URL('./',self.registration.scope);
const HOME=APP_ROOT.href;
const SHELL=[HOME,new URL('index.html',APP_ROOT).href,new URL('manifest.webmanifest',APP_ROOT).href,new URL('icon.svg',APP_ROOT).href];
self.addEventListener('install',event=>{event.waitUntil(caches.open(CACHE).then(cache=>cache.addAll(SHELL)).then(()=>self.skipWaiting()));});
self.addEventListener('activate',event=>{event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(key=>key!==CACHE).map(key=>caches.delete(key)))).then(()=>self.clients.claim()));});
self.addEventListener('fetch',event=>{
  const request=event.request;
  if(request.method!=='GET') return;
  const url=new URL(request.url);
  if(url.origin!==self.location.origin||!url.href.startsWith(APP_ROOT.href)) return;
  if(url.pathname.includes('/api/')||url.pathname.includes('/telegram/')) return;
  if(request.mode==='navigate'){
    event.respondWith(fetch(request).then(response=>{
      if(response.ok){const copy=response.clone();caches.open(CACHE).then(cache=>cache.put(HOME,copy));}
      return response;
    }).catch(()=>caches.match(HOME)));
    return;
  }
  event.respondWith(caches.match(request).then(cached=>cached||fetch(request)));
});
