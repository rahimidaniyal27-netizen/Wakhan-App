"""Private chats live in the red app now; the old page keeps only the call. «?old=1&call=ROOM» joins the call of that chat directly (also the
invite links p<room>c); when the call ends, or cannot start, the red chat opens again. During a call nothing is redirected.
Usage: patch_pc2.py INDEX_HTML -> PC2_OK / PC2_FAIL"""
import os, sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
if "WK_PC_V2" in s:
    print("PC2_OK already"); raise SystemExit(0)
if "WK_PC_V1" not in s or "async function pcList()" not in s or "async function pcOpen(rid)" not in s or "vcView=function()" not in s:
    print("PC2_FAIL %s: chat functions not found" % os.path.basename(p)); raise SystemExit(1)
s = s.rstrip("\n") + ('''
<script>/* WK_PC_V2: private chats live in the red page, only the call stays here */(function(){
var q=new URLSearchParams(location.search),sp="";try{sp=tg.initDataUnsafe.start_param||""}catch(e){}sp=sp||q.get("tgWebAppStartParam")||"";
var c=q.get("call")||"";if(!c&&!q.get("p")&&/^p[0-9a-f]{12}c$/.test(sp))c=sp.slice(1,13);if(!/^[0-9a-f]{12}$/.test(c))c="";
var busy=function(){try{return !!VC}catch(e){return false}},red=function(r){location.replace("/wk/?p=pc"+(r?"&r="+r:"")+location.hash)},never=function(){return new Promise(function(){})};
var po=window.pcOpen,pl=window.pcList,vv=window.voiceView,start=!!c;
window.pcOpen=function(r){if(busy())return po.apply(this,arguments);if(!start)red(r);return never()};
window.pcList=function(){if(busy())return pl.apply(this,arguments);if(!start)red("");return never()};
window.voiceView=function(){if(c&&!busy()){red(c);return}return vv.apply(this,arguments)};
if(c){var n=0,t=setInterval(function(){var ok=false;try{ok=!!(D&&D.uid&&window.vcJoin)}catch(e){}
if(ok){clearInterval(t);if(busy()){start=false;return}pcNav(true);window.vcJoin("p:"+c).then(function(){start=false;if(!busy()&&!document.querySelector("#app .empty"))red(c)},function(){start=false;red(c)})}
else if(++n>120){clearInterval(t);start=false;red(c)}},150)}
})();</script>
''')
open(p + ".new", "w", encoding="utf-8").write(s); os.replace(p + ".new", p)
print("PC2_OK")
