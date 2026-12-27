import hashlib,json,stat,zipfile
from pathlib import Path
root=Path(__file__).resolve().parent
meta=json.loads((root/'SOURCE.json').read_text());archive=root/'Wakhan-0.2.88-source.zip'
assert hashlib.sha256(archive.read_bytes()).hexdigest()==meta['source_sha256']
with zipfile.ZipFile(archive)as z:
 assert z.testzip()is None
 assert len(z.infolist())==meta['file_count']
 for i in z.infolist():
  p=Path(i.filename);assert not p.is_absolute()and'..'not in p.parts and not stat.S_ISLNK(i.external_attr>>16)
  assert p.parts[0]=='project'
 z.extractall('input288')
p=Path('input288/project');assert hashlib.sha256((p/'public/wakhan-shell.json').read_bytes()).hexdigest()==meta['shell_sha256']
pkg=json.loads((p/'package.json').read_text());assert pkg['wakhanBuild']==103 and pkg['version']=='0.2.88-beta'
assert hashlib.sha256((p/'signin-public.json').read_bytes()).hexdigest()==meta['public_signin_sha256']
g=root/'google-services.json'
if g.exists():
 assert hashlib.sha256(g.read_bytes()).hexdigest()==meta['google_services_sha256']
 assert [c['client_info']['android_client_info']['package_name']for c in json.loads(g.read_text())['client']]==['app.wakhan.music']
 (p/'android/app/google-services.json').write_bytes(g.read_bytes())
print('Push client file included:',g.exists())
print('Reviewed source SHA256, retained playback/photo shell, OAuth settings and build103 verified')
