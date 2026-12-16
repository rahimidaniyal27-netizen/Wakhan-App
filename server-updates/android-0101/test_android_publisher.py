import hashlib,importlib.util,json,os,sys,zipfile
from pathlib import Path
import pytest
spec=importlib.util.spec_from_file_location('publisher',Path(__file__).with_name('publish-android101.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def fixture(tmp_path):
 releases=tmp_path/'releases';releases.mkdir()
 (releases/'Wakhan.apk').write_bytes(b'previous signed android')
 (releases/'latest.json').write_text('{"build":95,"version":"0.2.80-beta","min_build":90,"notes":"keep me","url":"old","sha256":"old"}')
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
 assert json.loads((releases/'latest-android.json').read_text())['build']==101
 g=json.loads((releases/'latest.json').read_text())
 assert g['build']==101 and g['version']=='0.2.86-beta' and g['sha256']==report['sha256'] and g['url'].endswith('?build=101')
 assert g['min_build']==90 and g['notes']=='keep me'
 assert (tmp_path/'database.db').read_bytes()==b'user data sentinel'
 assert called==[report['sha256']]
 m.restore(m.published_paths(releases),backup)
 assert (releases/'Wakhan.apk').read_bytes()==b'previous signed android'
 assert not (releases/'latest-android.json').exists()
 assert json.loads((releases/'latest.json').read_text())['build']==95 and json.loads((releases/'latest.json').read_text())['notes']=='keep me'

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
  if calls==3:raise OSError('disk failure')
  return atomic(*args)
 monkeypatch.setattr(m,'atomic',fail_second)
 with pytest.raises(OSError):m.publish(m.published_paths(releases),signed,backup)
 assert (releases/'Wakhan.apk').read_bytes()==b'previous signed android'
 assert not (releases/'latest-android.json').exists()
 assert json.loads((releases/'latest.json').read_text())['build']==95 and json.loads((releases/'latest.json').read_text())['url']=='old'

def test_newer_build_refused_even_if_same_certificate(tmp_path,monkeypatch):
 (tmp_path/'aapt2').touch()
 monkeypatch.setattr(m,'certificate',lambda *a:m.EXPECTED_CERT)
 monkeypatch.setattr(m,'run',lambda *a,**k:"package: name='app.wakhan.music' versionCode='102' versionName='future'")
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
  z.writestr('assets/public/wakhan-release.json',json.dumps({'build':101,'version':'0.2.86-beta'}))
  z.writestr('assets/public/wakhan-shell.json','wrong shell')
 with pytest.raises(RuntimeError,match='CLIENT_SHELL_CHANGED'):m.verify_apk(path,tmp_path)


def test_latest_route_is_read_only_and_reports(monkeypatch):
 class R:
  def __enter__(s):return s
  def __exit__(s,*a):return False
  def read(s,n):return b'{"ok":true,"version":"0.2.86-beta","build":101}'
 class O:
  def open(s,url,timeout=0):
   assert url=='http://127.0.0.1:10010/api/app/latest';return R()
 monkeypatch.setattr(m.urllib.request,'build_opener',lambda *a:O())
 assert m.check_latest_route()[0]is True


def test_missing_latest_json_refused_before_any_write(tmp_path,monkeypatch):
 releases,backup,signed=fixture(tmp_path);(releases/'latest.json').unlink()
 monkeypatch.setattr(m,'verify_delivery',lambda h:None)
 with pytest.raises(RuntimeError,match='LATEST_JSON_MISSING'):m.publish(m.published_paths(releases),signed,backup)
 assert (releases/'Wakhan.apk').read_bytes()==b'previous signed android'

def test_embedded_language_packs_required(tmp_path,monkeypatch):
 path=tmp_path/'bad.apk';shell="WM15_VER='d7cbfd66cead'"
 monkeypatch.setattr(m,'SHELL_SHA',hashlib.sha256(shell.encode()).hexdigest())
 with zipfile.ZipFile(path,'w')as z:
  z.writestr('assets/public/wakhan-release.json',json.dumps({'build':101,'version':'0.2.86-beta'}))
  z.writestr('assets/public/wakhan-shell.json',shell)
 with pytest.raises(RuntimeError,match='CLIENT_LANGUAGE_FILES_MISSING'):m.verify_apk(path,tmp_path)

def test_backup_files_in_apk_rejected(tmp_path,monkeypatch):
 path=tmp_path/'bad.apk';shell="WM15_VER='d7cbfd66cead'"
 monkeypatch.setattr(m,'SHELL_SHA',hashlib.sha256(shell.encode()).hexdigest())
 with zipfile.ZipFile(path,'w')as z:
  z.writestr('assets/public/wakhan-release.json',json.dumps({'build':101,'version':'0.2.86-beta'}))
  z.writestr('assets/public/wakhan-shell.json',shell)
  for l in m.LANGS:z.writestr('assets/public/i18n/%s.json'%l,'{}')
  z.writestr('assets/public/wakhan-shell.json.pre-fix','x')
 with pytest.raises(RuntimeError,match='CLIENT_BACKUP_FILES_IN_APK'):m.verify_apk(path,tmp_path)
