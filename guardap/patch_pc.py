"""The red app is the home now. The old page keeps the private chats and the games: «?old=1&p=pc» opens the chat list directly, and its
buttons «home» and «profile» lead back to the red app (not during a call: leaving the page would end it).
Usage: patch_pc.py INDEX_HTML -> PC_OK / PC_FAIL"""
import os, sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
if "WK_PC_V1" in s:
    print("PC_OK already"); raise SystemExit(0)
A = '["plan","arena","groups","me","home"].includes(pp)'
if s.count(A) != 1 or "async function pcList()" not in s or "function go(p){PAGE=p;" not in s:
    print("PC_FAIL %s: start page or chat list not found" % os.path.basename(p)); raise SystemExit(1)
s = s.replace(A, '["plan","arena","groups","me","home","pc"].includes(pp)').rstrip("\n") + (
    '\n<script>/* WK_PC_V1: home and profile live in the red page */(function(){var g=window.go,call=function(){try{return !!VC}catch(e){return false}};'
    'window.go=function(p){if((p==="home"||p==="me")&&!call()){location.href="/wk/"+(p==="me"?"?p=me":"")+location.hash;return}return g.apply(this,arguments)};})();</script>\n')
open(p + ".new", "w", encoding="utf-8").write(s); os.replace(p + ".new", p)
print("PC_OK")
