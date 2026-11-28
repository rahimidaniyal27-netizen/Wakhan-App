const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path');
const {chromium}=require('/opt/codex/runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const root=path.resolve(__dirname,'..'),bundle=JSON.parse(fs.readFileSync(root+'/public/wakhan-shell.json'));
const current=bundle.programs.find(p=>p.id==='slr3.js').code,old=fs.readFileSync(__dirname+'/fixtures/salon-full-build96.js','utf8');
const controls=fs.readFileSync(root+'/src/salon-media.mjs','utf8').replaceAll('export function','function');
const media=fs.readFileSync(__dirname+'/fixtures/salon-native-aac.mp4');
const origin='https://music.kabulcafe.uk',passed=[];
(async()=>{
 const browser=await chromium.launch({executablePath:'/usr/bin/chromium',headless:true,args:['--no-sandbox','--autoplay-policy=user-gesture-required']});
 try{
  async function setup(code,autoMount=false){
   const ctx=await browser.newContext({viewport:{width:412,height:850},hasTouch:true}),page=await ctx.newPage(),requests=[];
   const boot=`window.TAB='c';window.CV='hall';window.CID='ROOM';window.ME={me:{id:1,name:'Owner'}};window.WK2L=()=> 'de';window.SX={speaker:true};window.VC={on:false,mute:true};window.WMC={joining:false,gesture:false};window.YTP=null;window.YTOK=false;window.CAT=performance.now();window.cExp=()=>0;window.cinStart=()=>{};window.ytLoad=()=>{};window.toast=()=>{};window.Capacitor={isNativePlatform:()=>true,getPlatform:()=>'android'};window.commands=[];window.wmcFinishMedia=()=>{};
window.serverState={ok:true,vid:'abcdefghijk',playing:true,t:0,dur:60,timeline_revision:1,seats:[{id:1,name:'Owner'},null],mine:0,can:true,media:{kind:'native',provider:'youtube',formats:[{height:0,url:'/api/app/rooms/ROOM/video?vid=abcdefghijk&lease=fixture'}]}};
window.api=async(path,body)=>{if(body)commands.push({path,body});return path.startsWith('/api/c/')?structuredClone(serverState):{ok:true,room:{name:'Room',is_owner:true},hall:{is_owner:true},messages:[],items:[],audience:[]}};window.CS=structuredClone(serverState);window.cinSet=function(j){j._cid=CID;CS=j;window.CVER=j.ver;CAT=performance.now()};`;
   const html='<html><head>'+bundle.head+'</head><body><main id="view"></main><script>'+boot+controls+';window.WakhanSalonMedia=createSalonControls({context:()=>null,request:api,apply:()=>{}});'+code+(autoMount?';void(async()=>{window.firstResponse=await api("/api/c/ROOM");cinSet(firstResponse);SLR3.mount()})()':'')+'</script></body></html>';
   await page.route('**/*',async route=>{
    const req=route.request(),u=new URL(req.url());if(req.isNavigationRequest())return route.fulfill({contentType:'text/html',body:html});
    if(u.pathname==='/api/app/rooms/ROOM/video'){
     requests.push(req.headers().range||null);let start=0,end=media.length-1,status=200;
     const match=/^bytes=(\d+)-(\d*)$/.exec(req.headers().range||'');if(match){start=+match[1];end=Math.min(match[2]?+match[2]:end,end);status=206}
     return route.fulfill({status,headers:{'Content-Type':'video/mp4','Content-Length':String(end-start+1),'Accept-Ranges':'bytes',...(status===206?{'Content-Range':`bytes ${start}-${end}/${media.length}`}:{})},body:media.subarray(start,end+1)});
    }
    return route.fulfill({status:404,body:''});
   });
   const errors=[];page.on('pageerror',e=>errors.push(e.message));await page.goto(origin+'/qa');
   return {ctx,page,requests,errors};
  }
  let f=await setup(old);
  const lost=await f.page.evaluate(async()=>{const j=await api('/api/c/ROOM');cinSet(structuredClone(serverState));return {api_media:j.media,state_media:CS.media}});
  assert.equal(lost.api_media,null);assert.equal(lost.state_media,null);await f.page.evaluate(()=>SLR3.mount());
  assert.equal(await f.page.locator('video.r-nv').count(),0);assert.equal(await f.page.locator('.r-ytc').count(),1);assert.equal(f.requests.length,0);
  passed.push('The complete build96 program reproduces both API-response and cinSet metadata deletion, followed by the inert legacy poster');await f.ctx.close();
  f=await setup(current,true);
  assert.equal(await f.page.evaluate(()=>firstResponse.media?.kind),'native');assert.equal(await f.page.evaluate(()=>CS.media?.kind),'native');assert.equal(await f.page.locator('.r-ytc').count(),0);
  await f.page.waitForSelector('.r-native-start',{timeout:5000});assert(f.requests.length>0);passed.push('The complete corrected salon preserves the API source through its state hook and mounts the native file player');
  const b=await f.page.locator('.r-native-start').boundingBox();
  const hit=await f.page.evaluate(({x,y})=>document.elementFromPoint(x,y)?.closest('.r-native-start')!==null,{x:b.x+b.width/2,y:b.y+b.height/2});assert(hit);
  await f.page.touchscreen.tap(b.x+b.width/2,b.y+b.height/2);
  await f.page.waitForFunction(()=>{const v=document.querySelector('video.r-nv');return !!v&&!v.paused&&!v.muted&&v.currentTime>.2});
  const audio=await f.page.evaluate(async()=>{const ctx=new AudioContext(),source=ctx.createMediaElementSource(document.querySelector('video.r-nv')),a=ctx.createAnalyser();source.connect(a);a.connect(ctx.destination);await ctx.resume();await new Promise(r=>setTimeout(r,100));const data=new Float32Array(a.fftSize);a.getFloatTimeDomainData(data);window.audioQA=ctx;return Math.sqrt(data.reduce((s,x)=>s+x*x,0)/data.length)});assert(audio>.001);
  assert.equal(await f.page.evaluate(()=>commands.length),0);assert.equal(await f.page.locator('.r-native-start').count(),0);passed.push('A real screen-coordinate touch through the full salon CSS and capture handlers starts an actual AAC signal without changing room state');
  await f.page.evaluate(async()=>{window.keptVideo=document.querySelector('video.r-nv');cinSet(await api('/api/c/ROOM'))});
  assert(await f.page.evaluate(()=>keptVideo===document.querySelector('video.r-nv')&&CS.media.kind==='native'));passed.push('A subsequent room poll retains native metadata and the playing video element');
  await f.page.evaluate(async()=>{serverState.playing=false;serverState.timeline_revision++;cinSet(await api('/api/c/ROOM'))});
  assert(await f.page.locator('video.r-nv').evaluate(v=>v.paused),'authoritative room pause must reach the mounted native player');
  await f.page.evaluate(async()=>{serverState.playing=true;serverState.timeline_revision++;cinSet(await api('/api/c/ROOM'))});
  await f.page.waitForFunction(()=>!document.querySelector('video.r-nv').paused,null,{timeout:5000});
  assert(await f.page.evaluate(()=>keptVideo===document.querySelector('video.r-nv')));passed.push('Authoritative pause/resume received through real room-state hooks reaches the existing native player');
  assert.deepEqual(f.errors,[]);await f.ctx.close();
  console.log(JSON.stringify({passed,physical_device:false,real_aac_signal:true},null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
