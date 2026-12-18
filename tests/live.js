// Abre o site publicado como um celular e registra o que acontece (viagem, passeio livre, relevo, sugestões).
const p=require('puppeteer');const fs=require('fs');
const URL=process.env.URL||'https://chakawtv.github.io/rota-real/';
const out='resultados';fs.mkdirSync(out,{recursive:true});const log=[];const L=(...a)=>{const s=a.join(' ');console.log(s);log.push(s)};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{const b=await p.launch({args:['--no-sandbox']});
 const ctx=b.defaultBrowserContext();await ctx.overridePermissions(new globalThis.URL(URL).origin,['geolocation']);
 async function open(lat,lon){const pg=await b.newPage();await pg.setGeolocation({latitude:lat,longitude:lon});
  await pg.setViewport({width:412,height:860,isMobile:true,hasTouch:true});
  pg.on('console',m=>{if(m.type()==='error')L('console',m.type(),m.text())});pg.on('pageerror',e=>L('pageerror',e.message));
  pg.on('requestfailed',r=>L('requestfailed',r.url().slice(0,110),r.failure()&&r.failure().errorText));
  pg.on('response',r=>{const u=r.url();if(/photon|nominatim|interpreter|osrm|elevation/.test(u))L('resp',r.status(),u.slice(0,110))});
  await pg.goto(URL+'?t='+Date.now(),{waitUntil:'networkidle2'});return pg}
 const menuOpen=pg=>pg.evaluate(()=>document.getElementById('menu').style.display!=='none');
 async function wait(pg,sec,tag){for(let i=0;i<sec;i++){await sleep(1000);if(!(await menuOpen(pg)))break}L(tag,'load=',await pg.$eval('#load',e=>e.textContent),'menuOpen=',await menuOpen(pg))}
 const sug=pg=>pg.$$eval('#sug button',a=>a.map(x=>x.textContent));
 // 1) Rio: sugestões para "barra" (deve vir Barra da Tijuca primeiro)
 let pg=await open(-22.9068,-43.1729);
 await pg.click('[data-go="vTrip"]');await pg.click('#vTrip .here');await sleep(4000);L('daqui(Rio):',await pg.$eval('#from',e=>e.value),await pg.$eval('#vTrip .here',e=>e.textContent));
 await pg.type('#to','barra');await sleep(3000);L('sugestoes barra:',JSON.stringify(await sug(pg)));await pg.screenshot({path:out+'/0_sugestoes_rio.png'});await pg.close();
 // 2) BH: viagem
 pg=await open(-19.8786,-43.9314);
 await pg.click('[data-go="vTrip"]');await pg.click('#vTrip .here');await sleep(4000);L('daqui(BH):',await pg.$eval('#from',e=>e.value));
 await pg.type('#to','Praça da Liberdade, Belo Horizonte');await sleep(2500);L('sugestoes:',JSON.stringify(await sug(pg)));
 await pg.click('#start');await wait(pg,150,'rota');await pg.screenshot({path:out+'/1_rota.png'});
 if(!(await menuOpen(pg))){await sleep(3000);L('game',JSON.stringify(await pg.evaluate(()=>({ways:__game.MAP.ways.length,elev:!!__game.MAP.elev&&[__game.MAP.elev.nx,__game.MAP.elev.ny,__game.MAP.elev.step],route:__game.route.length,instr:__game.instr,tunnels:__game.MAP.ways.filter(w=>w.tun).length}))));
  await pg.evaluate(()=>{__game.keys.up=true});await sleep(6000);await pg.screenshot({path:out+'/2_dirigindo.png'});}
 await pg.close();
 // 3) BH: passeio livre 1 km
 pg=await open(-19.8786,-43.9314);
 await pg.click('[data-go="vFree"]');await pg.click('#vFree .here');await sleep(4000);await pg.click('#areas button:nth-child(1)');await pg.click('#free');await wait(pg,150,'livre');await pg.screenshot({path:out+'/3_livre.png'});
 if(!(await menuOpen(pg)))L('livre game',JSON.stringify(await pg.evaluate(()=>({ways:__game.MAP.ways.length,elev:!!__game.MAP.elev&&[__game.MAP.elev.nx,__game.MAP.elev.ny,__game.MAP.elev.step],bbox:[__game.MAP.minX|0,__game.MAP.minY|0,__game.MAP.maxX|0,__game.MAP.maxY|0]}))));
 fs.writeFileSync(out+'/log.txt',log.join('\n'));await b.close()})().catch(e=>{L('FATAL',e.stack);fs.writeFileSync(out+'/log.txt',log.join('\n'));process.exit(0)});
