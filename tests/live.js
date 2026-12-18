// Abre o site publicado como um celular em BH e registra o que acontece.
const p=require('puppeteer');const fs=require('fs');
const URL=process.env.URL||'https://chakawtv.github.io/rota-real/';
const out='resultados';fs.mkdirSync(out,{recursive:true});const log=[];const L=(...a)=>{const s=a.join(' ');console.log(s);log.push(s)};
(async()=>{const b=await p.launch({args:['--no-sandbox']});
 const ctx=b.defaultBrowserContext();await ctx.overridePermissions(new globalThis.URL(URL).origin,['geolocation']);
 const pg=await b.newPage();await pg.setGeolocation({latitude:-19.8786,longitude:-43.9314});
 await pg.setViewport({width:412,height:860,isMobile:true,hasTouch:true});
 pg.on('console',m=>L('console',m.type(),m.text()));pg.on('pageerror',e=>L('pageerror',e.message));
 pg.on('requestfailed',r=>L('requestfailed',r.url().slice(0,120),r.failure()&&r.failure().errorText));
 pg.on('response',r=>{if(!/fonts|\.png|tile/.test(r.url()))L('resp',r.status(),r.url().slice(0,120))});
 await pg.goto(URL+'?t='+Date.now(),{waitUntil:'networkidle2'});
 const loadTxt=()=>pg.$eval('#load',e=>e.textContent);const menuOpen=()=>pg.evaluate(()=>document.getElementById('menu').style.display!=='none');
 async function wait(sec,tag){for(let i=0;i<sec;i++){await new Promise(r=>setTimeout(r,1000));if(!(await menuOpen()))break}L(tag,'load=',await loadTxt(),'menuOpen=',await menuOpen())}
 // 1) Onde estou + destino
 await pg.click('#here');await new Promise(r=>setTimeout(r,3000));L('here:',await loadTxt(),await pg.$eval('#from',e=>e.value));
 await pg.type('#to','Praça da Liberdade, Belo Horizonte');await pg.click('#start');await wait(120,'rota');
 await pg.screenshot({path:out+'/1_rota.png'});
 if(!(await menuOpen())){L('game',JSON.stringify(await pg.evaluate(()=>({ways:__game.MAP.ways.length,route:__game.route.length,instr:__game.instr,gps:document.getElementById('gpsD').textContent+' '+document.getElementById('gpsT').textContent}))));
   await pg.evaluate(()=>{__game.keys.up=true});await new Promise(r=>setTimeout(r,3000));await pg.screenshot({path:out+'/2_dirigindo.png'});
   await pg.evaluate(()=>{__game.keys.up=false;document.getElementById('pause').click()})}
 // 2) Passear livre
 await pg.click('#free');await wait(150,'livre');await pg.screenshot({path:out+'/3_livre.png'});
 if(!(await menuOpen()))L('livre game',JSON.stringify(await pg.evaluate(()=>({ways:__game.MAP.ways.length,bbox:[__game.MAP.minX|0,__game.MAP.minY|0,__game.MAP.maxX|0,__game.MAP.maxY|0]}))));
 fs.writeFileSync(out+'/log.txt',log.join('\n'));await b.close()})().catch(e=>{L('FATAL',e.stack);fs.writeFileSync(out+'/log.txt',log.join('\n'));process.exit(0)});
