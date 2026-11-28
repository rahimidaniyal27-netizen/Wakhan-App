import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const shell=JSON.parse(readFileSync(new URL('../public/wakhan-shell.json',import.meta.url),'utf8'));
const program=shell.programs.find(p=>p.id==='slr3.js').code;
function fixture(){
 const value={ok:true,vid:'abcdefghijk',playing:true,media:{kind:'native',provider:'youtube',formats:[{height:0,url:'/api/app/rooms/ROOM/video?vid=abcdefghijk&lease=fixture'}]}};
 const doc={body:{},getElementById:()=>null,querySelector:()=>null,addEventListener(){}};
 const context={console,document:doc,navigator:{},setTimeout(){},setInterval(){},clearTimeout(){},clearInterval(){},addEventListener(){},localStorage:{getItem:()=>null},MutationObserver:class{observe(){}},api:async()=>value,cinSet(j){context.CS=j}};
 context.window=context;vm.createContext(context);vm.runInContext(program,context);
 return {context,value};
}
test('complete salon program preserves the server-selected YouTube file and lease in API responses',async()=>{
 const {context,value}=fixture(),result=await context.api('/api/c/ROOM');
 assert.equal(result,value);assert.equal(result.media.provider,'youtube');assert(result.media.formats[0].url.endsWith('lease=fixture'));
});
test('complete salon state hook keeps native metadata across direct and repeated cinSet calls',()=>{
 const {context,value}=fixture();
 for(let i=0;i<3;i++){const next=structuredClone(value);context.cinSet(next);assert.equal(context.CS,next);assert.equal(context.CS.media.kind,'native');assert.equal(next.media.formats[0].url,value.media.formats[0].url)}
});
