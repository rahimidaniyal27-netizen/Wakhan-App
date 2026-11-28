const fs=require('node:fs'),assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {chromium}=require('/opt/codex/runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
(async()=>{
 const {androidCanvasBundle}=await import(pathToFileURL(process.cwd()+'/src/android-edge.mjs'));
 const bundle=androidCanvasBundle(JSON.parse(fs.readFileSync('public/wakhan-shell.json','utf8')),'android');
 // Use actual CSS rules from the retained shell, including its conflicting
 // no-header spacer and later .sl padding-top override.
 function rules(id,selectors){const code=bundle.programs.find(x=>x.id===id).code;return selectors.map(selector=>{const start=code.indexOf(selector+'{');assert(start>=0,selector);return code.slice(start,code.indexOf('}',start)+1)}).join('\n')}
 const css=fs.readFileSync('src/edge-canvas.css','utf8');
 const legacy=rules('sln3.js',['.sl','.sl'])+'\n.sl{padding-top:2px}'+rules('fix47.js',['body.wk47-nohead:not(.wk47-home) #view'])+rules('slr3.js',['.slr'])+rules('me3.js',['.m3-top','.m3-sq']);
 const browser=await chromium.launch({executablePath:'/usr/bin/chromium',headless:true,args:['--no-sandbox']});
 const checks=[];
 try{
  const page=await browser.newPage();
  for(const [width,height,top] of [[412,850,24],[360,740,32],[430,930,48],[850,412,0],[412,450,32]]){
   await page.setViewportSize({width,height});
   await page.setContent(`<html class="wk-android-edge"><head><style>*{box-sizing:border-box}body{margin:0} :root{--wk-android-safe-top:${top}px;--wk-st:${top}px;--s-bg:rgb(15,10,29)} ${css} ${legacy}</style></head><body class="sl-on wk47-nohead"><main id="view"><div data-wk-page-active><section class="sl"><button id="directory">Salon</button></section></div></main></body></html>`);
   const geometry=await page.evaluate(()=>{const s=document.querySelector('.sl').getBoundingClientRect(),b=document.querySelector('button').getBoundingClientRect();return {canvas:s.y,control:b.y,padding:getComputedStyle(document.querySelector('#view')).paddingTop}});
   assert.equal(geometry.canvas,0);assert.equal(geometry.padding,'0px');assert.equal(geometry.control,top+14);
   await page.evaluate(()=>{document.body.innerHTML='<section class="slr"><button>Room controls</button></section>'});
   const room=await page.locator('button').boundingBox();assert.equal(room.y,Math.max(10,top));
   await page.evaluate(()=>{document.body.innerHTML='<div class="m3-top"><button class="m3-sq">Me</button></div>'});
   const me=await page.locator('button').boundingBox();assert.equal(me.y,top+14);
   // Shadow-root components inherit the native inset custom property.
   const shadow=await page.evaluate(()=>{const host=document.createElement('div');document.body.replaceChildren(host);const root=host.attachShadow({mode:'open'});root.innerHTML='<style>button{margin-top:var(--wk-android-safe-top,env(safe-area-inset-top,0px))}</style><button>Music</button>';return root.querySelector('button').getBoundingClientRect().y});
   assert.equal(shadow,top);checks.push({width,height,top,directory:geometry,room_control:room.y,me_control:me.y,shadow_control:shadow});
  }
  console.log(JSON.stringify({passed:checks.length,physical_device:false,checks},null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
