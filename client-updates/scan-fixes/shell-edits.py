"""Adds this thread's shell edits (declared in the manifest) on top of the unified look. Run inside the project folder."""
import json,hashlib,pathlib
EDITS=[("ytp3.js"," playVideo(){this._send({cmd:'play'})}\n"," playVideo(){if(!this._st.vid)return;this._send({cmd:'play'})}/* no video yet: YouTube would answer «error 2» */\n"),
("ytp3.js",' seekTo(t,b){const d=+this._st.d||0;',' seekTo(t,b){if(!this._st.vid)return;/* no video yet: «error 2» would lock the room player */const d=+this._st.d||0;'),
('inline-13.js',"function nxYtError(code){WMC.error='youtube';","function nxYtError(code){WMC.error='youtube';NX.ytErrVid=CS?.vid||'';"),
('inline-13.js',"cinApply=function(){if(!CS?.media&&WMC.error==='youtube')return;return yeApply()};","cinApply=function(){if(!CS?.media&&WMC.error==='youtube'){if(CS?.vid&&NX.ytErrVid!==CS.vid){WMC.error='';NX.ytError=0;WMC.loaded=''}/* a new song must not stay locked by the last song's error */else return}return yeApply()};"),
('inline-13.js',"cinApply=function(){if(CS?.media?.kind==='native')return nxApplyNative();","cinApply=function(){if(CS?.media?.kind==='native'&&window.WakhanSalonMedia?.native(CS)!==false)return nxApplyNative();/* a YouTube song keeps the official player even when the server also names a copy */"),
("slr3.js","[dir=ltr].slr .h10b .h10-id.h10-id{padding:4px 16px 4px 4px!important}","[dir=ltr].slr .h10b .h10-id.h10-id{padding:4px 16px 4px 4px!important;margin-left:auto!important;margin-right:0!important}")]
S=pathlib.Path('public/wakhan-shell.json');M=pathlib.Path('tests/salon-patch-manifest.json');R=pathlib.Path('public/wakhan-release.json')
s=json.loads(S.read_text());m=json.loads(M.read_text())
for name,b,a in EDITS:
    p=[x for x in s['programs'] if x['id']==name][0]
    assert p['code'].count(b)==1,name
    p['code']=p['code'].replace(b,a);m['changes'].append({'program':name,'before':b,'after':a})
raw=json.dumps(s,ensure_ascii=False,separators=(',',':')).encode();old=hashlib.sha256(S.read_bytes()).hexdigest()
S.write_bytes(raw);r=R.read_text();assert old in r,'release sha'
R.write_text(r.replace(old,hashlib.sha256(raw).hexdigest()));M.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
