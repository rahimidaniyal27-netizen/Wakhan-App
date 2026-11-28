const fs=require('node:fs'),path=require('node:path'),{chromium}=require('/opt/codex/runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const root=__dirname+'/apk-public',media=fs.readFileSync('/workspace/wakhan-playback-0282/project/tests/fixtures/salon-native-aac.mp4');
(async()=>{
 const browser=await chromium.launch({executablePath:'/usr/bin/chromium',headless:true,args:['--no-sandbox','--autoplay-policy=user-gesture-required']});
 try{
 const context=await browser.newContext({viewport:{width:412,height:850},hasTouch:true});
 await context.addInitScript(()=>{
  window.__allowMedia=false;const play=HTMLMediaElement.prototype.play;HTMLMediaElement.prototype.play=function(){if(!window.__allowMedia)return Promise.reject(new DOMException('User activation required','NotAllowedError'));return play.call(this)};addEventListener('pointerdown',e=>{if(e.isTrusted)window.__allowMedia=true},true);window.androidBridge={};
  const methods={WakhanVault:['get','set','remove'],WakhanLocale:['safeArea','device','preferred','orientation','bars','notificationStatus'],WakhanMusic:['stopAll','control','loadTrack'],WakhanSignIn:['capabilities'],WakhanAudioSession:['update'],WakhanDownloads:['list'],App:['minimizeApp','getInfo'],StatusBar:['setStyle','setBackgroundColor'],SplashScreen:['hide'],Keyboard:['hide'],PushNotifications:['checkPermissions','requestPermissions','register','unregister','createChannel'],Browser:['close','open']};
  const saved={session:JSON.stringify({origin:'https://music.kabulcafe.uk',key:'wka1.'+'a'.repeat(24)+'.'+'b'.repeat(32),user:{id:1,first_name:'Owner'},new:false})};
  window.Capacitor={PluginHeaders:Object.entries(methods).map(([name,values])=>({name,methods:[...values.map(name=>({name,rtype:'promise'})),{name:'addListener',rtype:'callback'},{name:'removeListener',rtype:'promise'}]})),nativeCallback:()=> 'listener',nativePromise:async(plugin,method,value={})=>{
   if(plugin==='WakhanVault'){if(method==='get')return {value:saved[value.key]??null};if(method==='set')saved[value.key]=value.value;if(method==='remove')delete saved[value.key];return {}}
   if(plugin==='WakhanLocale'){if(method==='safeArea')return {width:412,top:28,bottom:0,left:0,right:0};if(method==='device')return {sdk:34,totalRamBytes:4000000000};if(method==='preferred')return {languages:['de'],country:'DE'}}
   if(plugin==='WakhanSignIn')return {google:true,ready:true};if(plugin==='PushNotifications')return {receive:'denied'};return {};
  }};
 });
 await context.routeWebSocket('**/*',ws=>ws.close());
 const page=await context.newPage(),errors=[],requests=[];
 page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')console.log('CONSOLE',m.text().slice(0,170))});
 const state={ok:true,vid:'abcdefghijk',title:'Fixture song',playing:true,t:0,dur:60,ver:1,timeline_revision:1,seats:[{id:1,name:'Owner'},null],mine:0,can:true,room:'ROOM',sync_epoch:'fixture',provider:'youtube',media:{kind:'native',provider:'youtube',formats:[{height:0,url:'/api/app/rooms/ROOM/video?vid=abcdefghijk&lease=fixture'}]}};
 await page.route('**/*',async route=>{
  const req=route.request(),u=new URL(req.url());
  if(u.origin==='https://localhost'){
   let p=path.join(root,u.pathname==='/'?'index.html':decodeURIComponent(u.pathname));
   if(fs.existsSync(p)&&fs.statSync(p).isFile())return route.fulfill({body:fs.readFileSync(p),contentType:p.endsWith('.js')?'text/javascript':p.endsWith('.json')?'application/json':p.endsWith('.css')?'text/css':p.endsWith('.html')?'text/html':p.endsWith('.svg')?'image/svg+xml':'application/octet-stream'});
  }
  if(u.pathname==='/api/app/rooms/ROOM/video'){
   requests.push({path:u.pathname,range:req.headers().range});let start=0,end=media.length-1,status=200;const r=/^bytes=(\d+)-(\d*)$/.exec(req.headers().range||'');if(r){start=+r[1];end=Math.min(r[2]?+r[2]:end,end);status=206}
   return route.fulfill({status,headers:{'Access-Control-Allow-Origin':'https://localhost','Content-Type':'video/mp4','Content-Length':String(end-start+1),'Accept-Ranges':'bytes',...(status===206?{'Content-Range':`bytes ${start}-${end}/${media.length}`}:{})},body:media.subarray(start,end+1)});
  }
  if(u.pathname.startsWith('/api/')){
   requests.push({path:u.pathname,method:req.method()});let response={ok:true,items:[],people:[],messages:[],groups:[],friends:[],unread:0};
   if(u.pathname==='/api/app/me')response={ok:true,uid:1,name:'Owner',complete:true,username:'owner',verified:true};
   else if(u.pathname==='/api/me')response={ok:true,me:{id:1,name:'Owner',first_name:'Owner',username:'owner'},groups:[],stats:{plays:0,srch:0,watched:0}};
   else if(u.pathname==='/api/app/config'||u.pathname==='/api/app/signin/config')response={ok:true,email:true,signin:{version:1,intent_version:1,capability_version:1,google:{android:true,ios:false}}};
   else if(u.pathname.startsWith('/api/c/')){response=state;await new Promise(r=>setTimeout(r,100))}
   else if(u.pathname==='/api/v51/hall')response={ok:true,hall:{code:'ROOM',is_owner:true,can:{enter:true,mic:false},locks:[],muted:[]}};
   else if(u.pathname==='/api/app/salon/room')response={ok:true,code:'ROOM',name:'Room',is_owner:true};
   else if(u.pathname==='/api/app/salon/check')response={ok:true,code:'ROOM',can_enter:true};
   else if(u.pathname==='/api/app/salon/home')response={ok:true,mine:{code:'ROOM',name:'Room',configured:true},followed:[],joined:[],recent:[]};
   return route.fulfill({contentType:'application/json',headers:{'Access-Control-Allow-Origin':'https://localhost'},body:JSON.stringify(response)});
  }
  return route.fulfill({status:404,body:''});
 });
 await page.goto('https://localhost/');
 await page.waitForTimeout(4000);
 console.log('BOOT',await page.evaluate(()=>({router:!!window.WakhanRouter,media:!!window.WakhanSalonMedia,slr:!!window.SLR3,error:document.querySelector('#auth-error')?.textContent,body:document.body.textContent.slice(0,220)})),errors);
 console.log('REQUESTS',requests.slice(0,25));
 if(await page.evaluate(()=>!!window.WakhanRouter)){
  await page.evaluate(()=>{go('c');void SLN3.enter('ROOM')});await page.waitForTimeout(4500);
  console.log('ROOM',await page.evaluate(()=>({CID,CV,TAB,kind:CS?.media?.kind,provider:CS?.media?.provider,native:WakhanSalonMedia.native(CS,CID),controller:typeof WakhanSalonMedia.native,videos:[...document.querySelectorAll('video')].map(v=>({cls:v.className,paused:v.paused,ready:v.readyState,error:v.error?.code})),btns:[...document.querySelectorAll('.r-native-start,.r-ytc')].map(v=>({cls:v.className,rect:JSON.stringify(v.getBoundingClientRect())})),state:CS})),errors);
  await page.screenshot({path:__dirname+'/full-apk.png'});console.log('ROOM REQUESTS',requests.slice(-20));
  const button=page.locator('.r-native-start');if(await button.count()){
   const b=await button.boundingBox();const x=b.x+b.width/2,y=b.y+b.height/2;console.log('TOUCH HIT',await page.evaluate(({x,y})=>({hit:document.elementFromPoint(x,y)?.outerHTML.slice(0,180),overlay:WakhanOverlays.active?.className,covered:document.querySelectorAll('[inert]').length}),{x,y}));
   await page.touchscreen.tap(x,y);await page.waitForTimeout(500);console.log('AFTER TOUCH',await page.evaluate(()=>({video:[...document.querySelectorAll('video')].map(v=>({cls:v.className,paused:v.paused,muted:v.muted,ready:v.readyState,time:v.currentTime,error:v.error?.code})),pending:document.querySelector('video.r-nv')?.__slrNative,buttons:document.querySelectorAll('.r-native-start').length})));
  }
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
