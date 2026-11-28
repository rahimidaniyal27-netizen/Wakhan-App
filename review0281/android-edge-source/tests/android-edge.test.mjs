import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
import {androidTopCSS,androidCanvasBundle,androidTopInset,installAndroidCanvas} from '../src/android-edge.mjs';
function fixture(){
 const win=new EventTarget(),doc=new EventTarget(),properties=new Map(),classes=new Set();
 Object.assign(win,{innerWidth:412,innerHeight:850});
 doc.hidden=false;doc.documentElement={style:{setProperty:(k,v)=>properties.set(k,v)},classList:{add:k=>classes.add(k)}};
 return {win,doc,properties,classes};
}
function frame(win,value){const e=new Event('wakhanSafeArea');e.detail=value;win.dispatchEvent(e)}
const settle=()=>new Promise(r=>setImmediate(r));
test('native dp geometry scales to CSS pixels and rejects invalid overlap',()=>{
 assert.equal(androidTopInset({width:412,top:32},412,850),32);
 assert.equal(androidTopInset({width:824,top:64},412,850),32);
 for(const v of [{width:0,top:32},{width:412,top:-1},{width:412,top:Infinity},{width:412,top:850}])assert.equal(androidTopInset(v,412,850),null);
});
test('CSS adapts top only, remains idempotent and preserves bottom insets',()=>{
 const css='padding:env(safe-area-inset-top,0px) env(safe-area-inset-bottom); margin:env(safe-area-inset-top)';
 const adapted=androidTopCSS(css);
 assert.equal(androidTopCSS(adapted),adapted);
 assert(adapted.includes('var(--wk-android-safe-top,env(safe-area-inset-top,0px))'));
 assert(adapted.includes('env(safe-area-inset-bottom)'));
});
test('complete Android shell remains executable; iOS and web keep the same bundle object',()=>{
 const b=JSON.parse(readFileSync('public/wakhan-shell.json','utf8')),before=JSON.stringify(b);
 assert.equal(androidCanvasBundle(b,'ios'),b);assert.equal(androidCanvasBundle(b,'web'),b);
 const adapted=androidCanvasBundle(b,'android');
 for(const program of adapted.programs)new vm.Script(program.code,{filename:program.id});
 assert.equal(JSON.stringify(b),before);assert(adapted.programs.some(p=>p.code.includes('--wk-android-safe-top')));
});
test('initial query sets controls inset without moving the canvas',async()=>{
 const f=fixture(),c=installAndroidCanvas({...f,platform:'android',read:async()=>({width:412,top:32})});
 assert.equal(await c.ready,32);assert.equal(f.properties.get('--wk-st'),'32px');assert(f.classes.has('wk-android-edge'));c.dispose();
});
test('a native inset event wins over an older asynchronous plugin query',async()=>{
 const f=fixture();let resolve;const c=installAndroidCanvas({...f,platform:'android',read:()=>new Promise(r=>resolve=r)});
 await Promise.resolve();frame(f.win,{width:412,top:48});resolve({width:412,top:24});await c.ready;
 assert.equal(f.properties.get('--wk-android-safe-top'),'48px');c.dispose();
});
test('rotation and keyboard resize refresh geometry without accumulating padding',async()=>{
 const f=fixture();let value={width:412,top:32},reads=0;
 const c=installAndroidCanvas({...f,platform:'android',read:async()=>{reads++;return value}});await c.ready;
 f.win.innerHeight=440;f.win.dispatchEvent(new Event('resize'));await settle();assert.equal(f.properties.get('--wk-st'),'32px');
 f.win.innerWidth=850;f.win.innerHeight=412;value={width:850,top:0};f.win.dispatchEvent(new Event('orientationchange'));await settle();assert.equal(f.properties.get('--wk-st'),'0px');assert.equal(reads,3);
 c.dispose();frame(f.win,{width:850,top:20});assert.equal(f.properties.get('--wk-st'),'0px');
});
test('iOS installation never queries or changes geometry',async()=>{
 const f=fixture(),c=installAndroidCanvas({...f,platform:'ios',read:()=>{throw Error('must not call')}});await c.ready;
 assert.equal(f.properties.size,0);assert.equal(f.classes.size,0);c.dispose();
});
test('an unavailable bridge can recover on resume without an unhandled rejection',async()=>{
 const f=fixture();let fail=true;const c=installAndroidCanvas({...f,platform:'android',read:async()=>{if(fail)throw Error('not ready');return {width:412,top:24}}});
 assert.equal(await c.ready,null);fail=false;f.doc.dispatchEvent(new Event('visibilitychange'));await settle();assert.equal(f.properties.get('--wk-st'),'24px');c.dispose();
});
