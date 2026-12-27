"""Adds this thread's shell edits (declared in the manifest) on top of the unified look. Run inside the project folder."""
import json,hashlib,pathlib
EDITS=[("ytp3.js"," playVideo(){this._send({cmd:'play'})}\n"," playVideo(){if(!this._st.vid)return;this._send({cmd:'play'})}/* no video yet: YouTube would answer «error 2» */\n"),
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
