#!/usr/bin/env python3
"""Sign and publish Android 0.2.85 / build100 using the owner's existing release key.
No application code, database, mail, SSH, VPN, browser or running service is changed.
Default: verify only. --apply signs/publishes. --rollback BACKUP restores APK only.
"""
import argparse,contextlib,hashlib,json,os,re,shutil,stat,subprocess,sys,tempfile,time,urllib.request,zipfile
from pathlib import Path
APP=Path('/opt/wakhan-app-0.2.11-li9z037x')
KEYS=Path('/opt/wakhan-android/keys/release.properties')
EXPECTED_APK='b9276106872a90e5fb36f376a89d6e925ea83964999f1e1bf7acdf01cdc4d5ec'
EXPECTED_CERT='eb3eab7d1e1b109187295ebe26e36d7ec4e260c12810f74c2c8114be8dbee1b4'
URL='https://github.com/rahimidaniyal27-netizen/Wakhan-App/releases/download/android-0.2.85-beta/Wakhan-0.2.85-unsigned.apk'
PUBLIC_URL='https://music.kabulcafe.uk/download/Wakhan.apk?build=100'
VERSION,BUILD='0.2.85-beta',100


def require(ok, code):
    if not ok:
        raise RuntimeError(code)

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def run(args, **kwargs):
    result = subprocess.run([str(v) for v in args], capture_output=True, timeout=kwargs.pop('timeout', 60), **kwargs)
    require(result.returncode == 0, 'COMMAND_FAILED:' + Path(str(args[0])).name)
    return result.stdout.decode('utf-8', 'replace')

def regular(path, maximum=32_000_000):
    require(path.is_file() and not path.is_symlink(), 'FILE_MISSING_OR_LINK:' + path.name)
    require(path.stat().st_size <= maximum, 'FILE_TOO_LARGE:' + path.name)

def atomic(path, raw, uid, gid, mode):
    fd, name = tempfile.mkstemp(prefix='.wk100-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(raw); f.flush(); os.fsync(f.fileno())
        os.chown(name, uid, gid); os.chmod(name, mode)
        os.replace(name, path)
        dirfd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try: os.fsync(dirfd)
        finally: os.close(dirfd)
    finally:
        with contextlib.suppress(FileNotFoundError): os.unlink(name)

def build_tools():
    candidates = []
    for base in ('/opt/android-sdk/build-tools', '/opt/android-sdk-linux/build-tools', '/usr/lib/android-sdk/build-tools'):
        path = Path(base)
        if path.is_dir():
            candidates.extend(p for p in path.iterdir() if re.fullmatch(r'\d+\.\d+\.\d+', p.name))
    candidates.sort(key=lambda p: tuple(map(int, p.name.split('.'))), reverse=True)
    for p in candidates:
        if all(os.access(p / cmd, os.X_OK) for cmd in ('apksigner', 'zipalign')):
            return p
    raise RuntimeError('ANDROID_BUILD_TOOLS_MISSING')

def certificate(tool, apk):
    text = run([tool / 'apksigner', 'verify', '--print-certs', apk])
    values = re.findall(r'^Signer #\d+ certificate SHA-256 digest: ([0-9a-fA-F]{64})$', text, re.M)
    require(len(values) == 1, 'ANDROID_CERTIFICATE_UNVERIFIED')
    return values[0].lower()

def properties(path):
    regular(path, 65536)
    out = {}
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith(('#', '!')): continue
        m = re.match(r'([^=:\s]+)\s*[=:]\s*(.*)', line)
        if m: out[m[1].lower()] = m[2].strip()
    def get(name):
        matches = [v for k, v in out.items() if k == name.lower() or k.endswith('.' + name.lower())]
        require(len(matches) <= 1, 'AMBIGUOUS_SIGNING_PROPERTY')
        return matches[0] if matches else ''
    return get

def snapshot(paths, backup):
    records = {}
    for name, path in paths.items():
        if path.exists() or path.is_symlink():
            regular(path, 150_000_000)
            st = path.stat(); saved = backup / 'files' / name
            saved.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            saved.write_bytes(path.read_bytes()); saved.chmod(0o600)
            records[name] = dict(existed=True, uid=st.st_uid, gid=st.st_gid, mode=stat.S_IMODE(st.st_mode), sha256=sha(saved))
        else:
            records[name] = dict(existed=False)
    (backup / 'restore.json').write_text(json.dumps(records, indent=2) + '\n')
    return records

def restore(paths, backup):
    records = json.loads((backup / 'restore.json').read_text())
    for name, item in records.items():
        path = paths[name]
        if item['existed']:
            source = backup / 'files' / name
            require(sha(source) == item['sha256'], 'BACKUP_CHANGED:' + name)
            atomic(path, source.read_bytes(), item['uid'], item['gid'], item['mode'])
        else:
            path.unlink(missing_ok=True)


def published_paths(releases):
    return {'Wakhan.apk': releases/'Wakhan.apk', 'latest-android.json': releases/'latest-android.json'}


def verify_apk(path, tools):
    regular(path,150_000_000)
    with zipfile.ZipFile(path) as z:
        require(z.testzip()is None,'APK_CORRUPT')
        release=json.loads(z.read('assets/public/wakhan-release.json'))
        require(release.get('build')==BUILD and release.get('version')==VERSION,'EMBEDDED_BUILD_MISMATCH')
        require(hashlib.sha256(z.read('assets/public/wakhan-shell.json')).hexdigest()=='6682a34776c559fc8d7fc5e086bbb1d1ab55ca46fcf2c866352a3db7f3aa4b1d','CLIENT_SHELL_CHANGED')
    aapt=tools/'aapt2'
    if not aapt.is_file():aapt=tools/'aapt'
    require(aapt.is_file(),'ANDROID_MANIFEST_TOOL_MISSING')
    info=run([aapt,'dump','badging',path])
    package=re.search(r"package: name='([^']+)' versionCode='([^']+)' versionName='([^']+)'",info)
    require(package is not None and package.groups()==('app.wakhan.music',str(BUILD),VERSION),'APK_MANIFEST_MISMATCH')


def check_current(path,tools):
    require(certificate(tools,path)==EXPECTED_CERT,'CURRENT_CERTIFICATE_CHANGED')
    aapt=tools/'aapt2'
    if not aapt.is_file():aapt=tools/'aapt'
    require(aapt.is_file(),'ANDROID_MANIFEST_TOOL_MISSING')
    info=run([aapt,'dump','badging',path])
    package=re.search(r"package: name='([^']+)' versionCode='([^']+)' versionName='([^']+)'",info)
    require(package is not None and package[1]=='app.wakhan.music','CURRENT_ANDROID_PACKAGE_CHANGED')
    require(int(package[2])<=BUILD,'NEWER_ANDROID_ALREADY_PUBLISHED')


def verify_delivery(expected):
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open('http://127.0.0.1:10010/download/Wakhan.apk?build=100',timeout=30)as response:
        require(response.status==200,'DOWNLOAD_ROUTE_FAILED')
        digest=hashlib.sha256();total=0
        while raw:=response.read(1024*1024):
            total+=len(raw);require(total<=150_000_000,'DOWNLOAD_ROUTE_TOO_LARGE');digest.update(raw)
    require(digest.hexdigest()==expected,'DOWNLOAD_ROUTE_SHA_MISMATCH')


def check_latest_route():
    # READ-ONLY, report only: never edits server code and never rolls back.
    try:
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open('http://127.0.0.1:10010/api/app/latest',timeout=15)as response:
            data=json.loads(response.read(65536).decode('utf-8','replace'))
        ok=data.get('version')==VERSION and int(data.get('build',0))==BUILD
        return ok,'version='+str(data.get('version'))+' build='+str(data.get('build'))
    except Exception as exc:
        return False,type(exc).__name__


def sign_android(source, current, work, tools):
    require(certificate(tools,current)==EXPECTED_CERT,'CURRENT_CERTIFICATE_CHANGED')
    get=properties(KEYS)
    store,sp,alias=get('storeFile'),get('storePassword'),get('keyAlias')
    kp=get('keyPassword')or sp
    require(store and sp,'SIGNING_PROPERTIES_INCOMPLETE')
    store=KEYS.parent/store;regular(store,2_000_000)
    env=dict(os.environ,WK100_SP=sp,WK100_KP=kp)
    aligned,signed=work/'aligned.apk',work/'Wakhan-0.2.85-build100.apk'
    run([tools/'zipalign','-f','-P','16','4',source,aligned])
    command=[tools/'apksigner','sign','--ks',store,'--ks-pass','env:WK100_SP','--key-pass','env:WK100_KP','--out',signed]
    if alias:command+=['--ks-key-alias',alias]
    run(command+[aligned],env=env,timeout=120)
    require(certificate(tools,signed)==EXPECTED_CERT,'ANDROID_CERTIFICATE_CHANGED')
    run([tools/'zipalign','-c','-P','16','4',signed]);verify_apk(signed,tools)
    return signed


def download(destination):
    deadline=time.monotonic()+180
    request=urllib.request.Request(URL,headers={'User-Agent':'Wakhan-Android100-owner-publisher'})
    with urllib.request.urlopen(request,timeout=40)as response,destination.open('xb')as output:
        total=0
        while raw:=response.read(1024*1024):
            total+=len(raw);require(total<=150_000_000 and time.monotonic()<deadline,'DOWNLOAD_LIMIT');output.write(raw)
    require(sha(destination)==EXPECTED_APK,'ANDROID_SHA_MISMATCH')


def publish(paths,signed,backup):
    # Only these two download files are writable. Global latest.json is kept
    # unchanged because this is an Android-only release and iPhone stays on its own build.
    records=snapshot(paths,backup)
    current=paths['Wakhan.apk'];item=records['Wakhan.apk']
    require(item['existed'],'CURRENT_ANDROID_MISSING')
    try:
        atomic(current,signed.read_bytes(),item['uid'],item['gid'],item['mode'])
        report={'version':VERSION,'build':BUILD,'platform':'android','sha256':sha(signed),'url':PUBLIC_URL,'certificate_sha256':EXPECTED_CERT,'device_verified':False}
        meta=records['latest-android.json']
        atomic(paths['latest-android.json'],(json.dumps(report,indent=2)+'\n').encode(),meta.get('uid',item['uid']),meta.get('gid',item['gid']),meta.get('mode',0o644))
        require(sha(current)==sha(signed),'PUBLISHED_APK_MISMATCH')
        verify_delivery(sha(signed))
    except BaseException:
        restore(paths,backup);raise
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',action='store_true');parser.add_argument('--rollback',type=Path)
    args=parser.parse_args();require(not(args.apply and args.rollback),'INCOMPATIBLE_OPTIONS')
    require(os.geteuid()==0,'RUN_AS_ROOT');os.umask(0o077)
    releases=APP/'releases'
    require(releases.is_dir()and not releases.is_symlink()and not releases.stat().st_mode&0o022,'UNTRUSTED_RELEASE_DIRECTORY')
    paths=published_paths(releases)
    for path in paths.values():
        if path.exists()or path.is_symlink():regular(path,150_000_000)
    if args.rollback:
        backup=args.rollback
        require(backup.parent==Path('/root')and backup.name.startswith('wakhan-android100-backup-')and backup.is_dir()and not backup.is_symlink(),'UNTRUSTED_BACKUP')
        require(backup.stat().st_uid==0 and not backup.stat().st_mode&0o077,'UNTRUSTED_BACKUP')
        regular(backup/'restore.json',65536)
        require(set(json.loads((backup/'restore.json').read_text()))==set(paths),'BACKUP_PATHS_CHANGED')
        restore(paths,backup);print('فایل اندروید قبلی برگشت؛ داده و سرویس‌ها تغییر نکردند.');return
    tool=build_tools();regular(paths['Wakhan.apk'],150_000_000)
    check_current(paths['Wakhan.apk'],tool)
    if paths['latest-android.json'].exists():
        require(int(json.loads(paths['latest-android.json'].read_text()).get('build',0))<=BUILD,'NEWER_ANDROID_ALREADY_PUBLISHED')
    if not args.apply:
        print('بررسی اولیه موفق؛ برای امضا و انتشار همین دستور را با --apply اجرا کنید.');return
    with tempfile.TemporaryDirectory(prefix='wakhan-android100-sign-',dir='/root')as directory:
        work=Path(directory);source=work/'unsigned.apk'
        print('دریافت و بررسی اندروید 0.2.85 / build100…',flush=True)
        download(source);verify_apk(source,tool)
        print('امضا با کلید قبلی روی همین سرور؛ کلید از سرور خارج نمی‌شود.',flush=True)
        signed=sign_android(source,paths['Wakhan.apk'],work,tool)
        # Recheck immediately before replacing a previously published APK.
        check_current(paths['Wakhan.apk'],tool)
        backup=Path(tempfile.mkdtemp(prefix='wakhan-android100-backup-',dir='/root'))
        report=publish(paths,signed,backup)
        (backup/'RESULT.json').write_text(json.dumps(report,indent=2)+'\n')
        print('آماده شد: Android 0.2.85 / build100 — امضا با نسخهٔ قبلی برابر است.')
        print(PUBLIC_URL)
        ok,seen=check_latest_route()
        if ok:print('/api/app/latest همین نسخه را نشان می‌دهد: '+seen)
        else:print('هشدار: /api/app/latest هنوز نسخهٔ 0.2.85-beta / 100 را نشان نمی‌دهد ('+seen+'). به کدنویس خبر بده؛ فایل دانلود درست منتشر شد و چیزی تغییر نکرد.')
        print('پشتیبان APK قبلی: '+str(backup))
        print('برگشت فایل دانلود: python3 '+str(Path(__file__).resolve())+' --rollback '+str(backup))
        print('سرور، کد برنامه، دیتابیس، ایمیل، SSH، VPN و نسخهٔ آیفون تغییر نکردند.')


if __name__=='__main__':
    try:main()
    except Exception as exc:
        code=str(exc)if isinstance(exc,RuntimeError)else type(exc).__name__
        print('STOP: '+code,file=sys.stderr);sys.exit(1)
