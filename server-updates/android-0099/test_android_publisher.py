import hashlib,importlib.util,json,os,sys,zipfile
from pathlib import Path
import pytest
spec=importlib.util.spec_from_file_location('publisher',Path(__file__).with_name('publish-android99.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def fixture(tmp_path):
 releases=tmp_path/'releases';releases.mkdir()
 (releases/'Wakhan.apk').write_bytes(b'previous signed android')
 (releases/'latest.json').write_text('{"build":95,"version":"0.2.80-beta"}')
 (tmp_path/'database.db').write_bytes(b'user data sentinel')
 backup=tmp_path/'backup';backup.mkdir(mode=0o700)
 signed=tmp_path/'signed.apk';signed.write_bytes(b'new signed android')
 return releases,backup,signed

def test_only_android_outputs_change_and_rollback_restores(tmp_path,monkeypatch):
 releases,backup,signed=fixture(tmp_path)
 called=[];monkeypatch.setattr(m,'verify_delivery',lambda h:called.append(h))
 monkeypatch.setattr(m,'run',lambda *a,**k:pytest.fail('No service or shell commands during file publication'))
 report=m.publish(m.published_paths(releases),signed,backup)
 assert (releases/'Wakhan.apk').read_bytes()==signed.read_bytes()
 assert json.loads((releases/'latest-android.json').read_text())['build']==99
 assert json.loads((releases/'latest.json').read_text())['build']==95
 assert (tmp_path/'database.db').read_bytes()==b'user data sentinel'
 assert called==[report['sha256']]
 m.restore(m.published_paths(releases),backup)
 assert (releases/'Wakhan.apk').read_bytes()==b'previous signed android'
 assert not (releases/'latest-android.json').exists()

def test_route_failure_restores_previous_downloads(tmp_path,monkeypatch):
 releases,backup,signed=fixture(tmp_path)
 monkeypatch.setattr(m,'verify_delivery',lambda _:m.require(False,'DOWNLOAD_ROUTE_SHA_MISMATCH'))
 with pytest.raises(RuntimeError,match='DOWNLOAD_ROUTE_SHA_MISMATCH'):m.publish(m.published_paths(releases),signed,backup)
 assert (releases/'Wakhan.apk').read_bytes()==b'previous signed android'
 assert not (releases/'latest-android.json').exists()
 assert json.loads((releases/'latest.json').read_text())['build']==95

def test_write_failure_restores_previous_files(tmp_path,monkeypatch):
 releases,backup,signed=fixture(tmp_path)
 atomic=m.atomic;calls=0
 def fail_second(*args):
  nonlocal calls
  calls+=1
  if calls==2:raise OSError('disk failure')
  return atomic(*args)
 monkeypatch.setattr(m,'atomic',fail_second)
 with pytest.raises(OSError):m.publish(m.published_paths(releases),signed,backup)
 assert (releases/'Wakhan.apk').read_bytes()==b'previous signed android'
 assert not (releases/'latest-android.json').exists()

def test_newer_build_refused_even_if_same_certificate(tmp_path,monkeypatch):
 (tmp_path/'aapt2').touch()
 monkeypatch.setattr(m,'certificate',lambda *a:m.EXPECTED_CERT)
 monkeypatch.setattr(m,'run',lambda *a,**k:"package: name='app.wakhan.music' versionCode='100' versionName='future'")
 with pytest.raises(RuntimeError,match='NEWER_ANDROID_ALREADY_PUBLISHED'):m.check_current(tmp_path/'current.apk',tmp_path)

def test_wrong_current_certificate_never_reads_private_key(tmp_path,monkeypatch):
 monkeypatch.setattr(m,'certificate',lambda *a:'0'*64)
 monkeypatch.setattr(m,'properties',lambda *a:pytest.fail('must reject before reading private signing settings'))
 with pytest.raises(RuntimeError,match='CURRENT_CERTIFICATE_CHANGED'):m.sign_android(tmp_path/'source',tmp_path/'current',tmp_path,tmp_path)

def test_default_preflight_never_signs_or_downloads(tmp_path,monkeypatch):
 releases,backup,signed=fixture(tmp_path)
 monkeypatch.setattr(m,'APP',tmp_path);monkeypatch.setattr(m.os,'geteuid',lambda:0)
 monkeypatch.setattr(m,'build_tools',lambda:tmp_path)
 monkeypatch.setattr(m,'check_current',lambda *a:None)
 monkeypatch.setattr(m,'download',lambda *a:pytest.fail('read-only preflight must not download'))
 monkeypatch.setattr(m,'sign_android',lambda *a:pytest.fail('read-only preflight must not sign'))
 monkeypatch.setattr(sys,'argv',['publisher'])
 m.main();assert (releases/'Wakhan.apk').read_bytes()==b'previous signed android'

def test_embedded_wrong_shell_rejected_before_signing(tmp_path):
 path=tmp_path/'bad.apk'
 with zipfile.ZipFile(path,'w')as z:
  z.writestr('assets/public/wakhan-release.json',json.dumps({'build':99,'version':'0.2.84-beta'}))
  z.writestr('assets/public/wakhan-shell.json','wrong shell')
 with pytest.raises(RuntimeError,match='CLIENT_SHELL_CHANGED'):m.verify_apk(path,tmp_path)
