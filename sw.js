// Rota Real: keeps the game on the device so it opens without internet.
// The game page: always try the internet first (so updates show up at once), use the saved copy only when offline.
// Big map file and fonts: saved copy first.
const C='rotareal-v3';
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(['./','./index.html','./cidades/bh.json']).catch(()=>{})));self.skipWaiting()});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{
  const r=e.request,u=new URL(r.url);
  if(r.method!=='GET')return;
  const mine=u.origin===location.origin,font=/fonts\.(googleapis|gstatic)\.com$/.test(u.hostname);
  if(!mine&&!font)return;
  const page=mine&&(r.mode==='navigate'||/\/(index\.html)?$/.test(u.pathname));
  e.respondWith(caches.open(C).then(async c=>{
    const hit=await c.match(r,{ignoreSearch:mine});
    if(page){
      try{const res=await Promise.race([fetch(r,{cache:'no-store'}),new Promise((_,no)=>setTimeout(no,6000))]);if(res&&res.ok){c.put(r,res.clone());if(r.mode==='navigate'&&/\/(index\.html)?$/.test(u.pathname))c.put('./index.html',res.clone())}return res}
      catch(_){return hit||(await c.match('./index.html'))||(await c.match('./'))}
    }
    const net=fetch(r).then(res=>{if(res&&(res.ok||res.type==='opaque'))c.put(r,res.clone());return res}).catch(()=>hit);
    return hit||net;
  }));
});
