import copy,importlib.util,json
from pathlib import Path
import pytest
spec=importlib.util.spec_from_file_location('check',Path(__file__).with_name('check-salon-response.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def state():return {'ok':True,'playing':True,'vid':'abcdefghijk','media':{'kind':'native','provider':'youtube','formats':[{'height':0,'url':'/api/app/rooms/ROOM/video?vid=abcdefghijk&lease=PRIVATE_LEASE'}]}}
def test_accepts_real_relative_leased_route_without_exporting_secrets():
 v=state();r=m.contract('ROOM',v,200);assert r['native_guard_accepts'];assert 'PRIVATE_LEASE'not in json.dumps(r);assert 'abcdefghijk'not in json.dumps(r)
@pytest.mark.parametrize('part,value,field',[('kind',None,'native_guard_accepts'),('provider','archive','native_guard_accepts')])
def test_rejected_media_variants(part,value,field):
 v=state();v['media'][part]=value;assert not m.contract('ROOM',v,200)[field]
@pytest.mark.parametrize('url,field',[('https://evil.invalid/api/app/rooms/ROOM/video?vid=abcdefghijk&lease=x','origin_matches'),('/api/app/rooms/OTHER/video?vid=abcdefghijk&lease=x','room_path_matches'),('/api/app/rooms/ROOM/video?vid=other-id-00&lease=x','video_query_matches'),('/api/app/rooms/ROOM/video?vid=abcdefghijk','lease_present')])
def test_each_failed_native_check_is_identified(url,field):
 v=state();v['media']['formats'][0]['url']=url;r=m.contract('ROOM',v,200);assert not r[field];assert not r['native_guard_accepts']
def test_distinguishes_null_or_missing_media_and_handles_malformed_formats():
 v=state();v['media']=None;assert m.contract('ROOM',v,200)['media_kind']=='null';del v['media'];assert m.contract('ROOM',v,200)['media_kind']=='missing'
 for formats in [None,{},[],[None],[{}]]:
  v=state();v['media']['formats']=formats;assert not m.contract('ROOM',v,200)['native_guard_accepts']
def test_main_uses_current_owner_room_and_only_gets_with_origins(monkeypatch,capsys):
 monkeypatch.setattr(m,'context',lambda root:('http://127.0.0.1:10010','PRIVATE_TOKEN'));calls=[]
 def request(base,token,path,origin=None):
  calls.append((base,token,path,origin));return 200,{'mine':{'code':'ROOM'}}if path=='/api/app/salon/home'else state()
 monkeypatch.setattr(m,'request',request);m.main();raw=capsys.readouterr().out
 assert 'PRIVATE_TOKEN'not in raw and 'PRIVATE_LEASE'not in raw
 assert len(calls)==4 and [r[3]for r in calls]==[None,None,'https://localhost','capacitor://localhost']
 assert all('/api/c/ROOM?v=-1'==r[2]for r in calls[1:])
 assert '"native_guard_accepts": true'in raw
