import hashlib,json,os,re,subprocess,zipfile
from pathlib import Path
meta=json.loads(Path('../../delivery0287/SOURCE.json').read_text())
source=Path('android/app/build/outputs/apk/release/app-release-unsigned.apk');output=Path('Wakhan-0.2.87-unsigned.apk')
aapt=Path(os.environ['ANDROID_HOME'])/'build-tools/36.0.0/aapt2'
badging=subprocess.check_output([aapt,'dump','badging',source],text=True)
package=re.search(r"package: name='([^']+)' versionCode='([^']+)' versionName='([^']+)'",badging)
assert package and package.groups()==('app.wakhan.music','102','0.2.87-beta')
with zipfile.ZipFile(source)as z:
 assert z.testzip()is None
 assert hashlib.sha256(z.read('assets/public/wakhan-shell.json')).hexdigest()==meta['shell_sha256']
 release=json.loads(z.read('assets/public/wakhan-release.json'));assert release['build']==102 and release['version']=='0.2.87-beta'
 config=json.loads(z.read('assets/capacitor.config.json'));assert config['plugins']['StatusBar']['overlaysWebView']is True and config['plugins']['StatusBar']['backgroundColor']=='#00000000'
 dex=b''.join(z.read(n)for n in z.namelist()if n.endswith('.dex'))
 for marker in [b'WakhanVault',b'WakhanSignIn',b'wakhan.personal',b'WakhanEdgeInsets',b'wakhanSafeArea']:assert marker in dex,marker
 js=b''.join(z.read(n)for n in z.namelist()if n.startswith('assets/public/assets/')and n.endswith('.js'))
 assert b'--wk-android-safe-top'in js and b'WakhanAndroidCanvas'in js
 home=z.read('assets/public/home-ui/src/home.js');assert b'r2-rank'in home and b'r2-continue'in home
 assert b'home-r2.css'in z.read('assets/public/home-ui/index.html')
push=Path('android/app/google-services.json').exists()
with zipfile.ZipFile(source)as z:assert json.loads(z.read('assets/public/build-flags.json'))=={'push':push}
strings=subprocess.check_output([aapt,'dump','resources',source],text=True)
assert ('string/google_app_id'in strings)is push
if push:assert json.loads(Path('android/app/google-services.json').read_text())['client'][0]['client_info']['mobilesdk_app_id']in strings
permissions=subprocess.check_output([aapt,'dump','permissions',source],text=True)
for p in ['CAMERA','ACCESS_FINE_LOCATION','ACCESS_COARSE_LOCATION','RECORD_AUDIO','POST_NOTIFICATIONS']:assert 'android.permission.'+p in permissions,p
LANGS='ar de en es fa fr hi id ps pt ru tr ur uz zh'.split()
with zipfile.ZipFile(source)as z:
 names=z.namelist()
 for l in LANGS:assert 'assets/public/i18n/%s.json'%l in names,l
 shell=z.read('assets/public/wakhan-shell.json').decode()
 assert "WM15_VER='d7cbfd66cead'" in shell
 bad=[n for n in names if n.startswith('assets/')and(n.endswith(('.bak','~','.orig'))or'.pre-'in n or'backup'in n.lower())]
 assert not bad,bad
output.write_bytes(source.read_bytes())
result=dict(version='0.2.87-beta',build=102,package='app.wakhan.music',signed=False,installation='Requires original release key signing on owner server',sha256=hashlib.sha256(output.read_bytes()).hexdigest(),source_sha256=meta['source_sha256'],shell_sha256=meta['shell_sha256'],client_tests=222,device_verified=False,push=push,backend_update_required=False,android_certificate_sha256=meta['android_certificate_sha256'])
Path('android-build-result.json').write_text(json.dumps(result,indent=2)+'\n')
print('Verified Android 0.2.87 build102 manifest, shell, release, status config and native classes')
