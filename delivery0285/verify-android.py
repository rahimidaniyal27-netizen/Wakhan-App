import hashlib,json,os,re,subprocess,zipfile
from pathlib import Path
meta=json.loads(Path('../../delivery0285/SOURCE.json').read_text())
source=Path('android/app/build/outputs/apk/release/app-release-unsigned.apk');output=Path('Wakhan-0.2.85-unsigned.apk')
aapt=Path(os.environ['ANDROID_HOME'])/'build-tools/36.0.0/aapt2'
badging=subprocess.check_output([aapt,'dump','badging',source],text=True)
package=re.search(r"package: name='([^']+)' versionCode='([^']+)' versionName='([^']+)'",badging)
assert package and package.groups()==('app.wakhan.music','100','0.2.85-beta')
with zipfile.ZipFile(source)as z:
 assert z.testzip()is None
 assert hashlib.sha256(z.read('assets/public/wakhan-shell.json')).hexdigest()==meta['shell_sha256']
 release=json.loads(z.read('assets/public/wakhan-release.json'));assert release['build']==100 and release['version']=='0.2.85-beta'
 config=json.loads(z.read('assets/capacitor.config.json'));assert config['plugins']['StatusBar']['overlaysWebView']is True and config['plugins']['StatusBar']['backgroundColor']=='#00000000'
 dex=b''.join(z.read(n)for n in z.namelist()if n.endswith('.dex'))
 for marker in [b'WakhanVault',b'WakhanSignIn',b'wakhan.personal',b'WakhanEdgeInsets',b'wakhanSafeArea']:assert marker in dex,marker
 js=b''.join(z.read(n)for n in z.namelist()if n.startswith('assets/public/assets/')and n.endswith('.js'))
 assert b'--wk-android-safe-top'in js and b'WakhanAndroidCanvas'in js
 home=z.read('assets/public/home-ui/src/home.js');assert b'r2-rank'in home and b'r2-continue'in home
 assert b'home-r2.css'in z.read('assets/public/home-ui/index.html')
output.write_bytes(source.read_bytes())
result=dict(version='0.2.85-beta',build=100,package='app.wakhan.music',signed=False,installation='Requires original release key signing on owner server',sha256=hashlib.sha256(output.read_bytes()).hexdigest(),source_sha256=meta['source_sha256'],shell_sha256=meta['shell_sha256'],client_tests=212,device_verified=False,backend_update_required=True,android_certificate_sha256=meta['android_certificate_sha256'])
Path('android-build-result.json').write_text(json.dumps(result,indent=2)+'\n')
print('Verified Android 0.2.85 build100 manifest, shell, release, status config and native classes')
