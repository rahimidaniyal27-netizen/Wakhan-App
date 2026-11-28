#!/usr/bin/env python3
"""Read the actual salon response shape; no install or service changes."""
import hashlib,hmac,json,os,re,sqlite3,stat,subprocess,sys,time
from pathlib import Path
import urllib.request,urllib.error,urllib.parse
APP=Path('/opt/wakhan-app-0.2.11-li9z037x')
ORIGIN='https://music.kabulcafe.uk'
PIN='98a4d336d5d8912f830d8522bd0a1330201b04701a2d4aa2fd9ee7a4b383fa00'


def require(value, code):
    if not value:
        raise RuntimeError(code)

def context(root):
    require(os.geteuid() == 0, 'RUN_AS_OWNER_ROOT')
    require(hashlib.sha256((root / 'wakhan_app.py').read_bytes()).hexdigest() == PIN, 'ACCOUNT_SOURCE_CHANGED')
    pid = int(subprocess.run(['systemctl', 'show', 'wakhan-app', '--property=MainPID', '--value'],
        capture_output=True, text=True, check=True, timeout=8).stdout.strip())
    require(pid > 0, 'SERVICE_NOT_RUNNING')
    proc = Path('/proc') / str(pid)
    args = (proc / 'cmdline').read_bytes().decode().split('\0')
    require('--config' in args, 'CONFIG_LOCATION_UNAVAILABLE')
    path = Path(args[args.index('--config') + 1])
    if not path.is_absolute():
        path = (proc / 'cwd').resolve() / path
    settings = json.loads(path.read_text())
    owner, port = int(settings['owner']), int(settings.get('port', 10010))
    require(1024 <= port <= 65535, 'INVALID_APP_PORT')
    database = Path(settings['database'])
    if not database.is_absolute():
        database = (proc / 'cwd').resolve() / database
    with sqlite3.connect(database.resolve().as_uri() + '?mode=ro', uri=True, timeout=2) as db:
        db.execute('PRAGMA query_only=ON')
        row = db.execute('SELECT done,blocked FROM wka_accounts WHERE uid=?', (owner,)).fetchone()
        require(row and row[0] and not row[1], 'OWNER_ACCOUNT_NOT_READY')
        row = db.execute('SELECT sid,seen FROM wka_sessions WHERE uid=? ORDER BY seen DESC LIMIT 1', (owner,)).fetchone()
        require(row and re.fullmatch(r'[A-Za-z0-9_-]{24}', str(row[0])) and time.time() - row[1] < 180 * 86400,
                'OPEN_WAKHAN_WITH_OWNER_ACCOUNT_FIRST')
        sid = row[0]
    key_path = Path(settings['session_key_file'])
    if not key_path.is_absolute():
        key_path = (proc / 'cwd').resolve() / key_path
    fd = os.open(key_path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        st = os.fstat(fd)
        require(stat.S_ISREG(st.st_mode) and not st.st_mode & 0o077, 'PRIVATE_KEY_PERMISSIONS')
        key = os.read(fd, 33)
        require(len(key) == 32, 'PRIVATE_KEY_SIZE')
    finally:
        os.close(fd)
    token = 'wka1.' + sid + '.' + hmac.new(key, sid.encode(), hashlib.sha256).hexdigest()[:32]
    return 'http://127.0.0.1:' + str(port), token

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None
def request(base,token,path,origin=None):
    require(path.startswith('/api/') and '\r' not in path and '\n' not in path,'INVALID_API_PATH')
    headers={'X-Init':token,'User-Agent':'Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/130.0.0.0 Mobile Safari/537.36','Accept':'application/json'}
    if origin:headers['Origin']=origin
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect)
    try:
        with opener.open(urllib.request.Request(base+path,headers=headers),timeout=12)as response:
            raw=response.read(2_000_001);require(len(raw)<=2_000_000,'API_RESPONSE_SIZE')
            value=json.loads(raw);require(isinstance(value,dict),'INVALID_JSON_RESPONSE')
            return response.status,value
    except urllib.error.HTTPError as e:return e.code,{}
    except Exception:return None,{}


def contract(code,value,status):
    media=value.get('media');m=media if isinstance(media,dict)else{}
    kind=m.get('kind');provider=m.get('provider');vid=value.get('vid')
    formats=m.get('formats');formats=formats if isinstance(formats,list)else[]
    valid_vid=isinstance(vid,str)and re.fullmatch(r'[A-Za-z0-9_-]{11}',vid)is not None
    result={'status':status,'playing':value.get('playing')is True,'youtube_id':valid_vid,'media_kind':kind if kind in ('native','soundcloud','youtube')else 'null'if media is None and 'media'in value else 'missing'if 'media'not in value else 'other','provider':provider if provider in ('youtube','soundcloud','archive')else 'missing'if provider is None else 'other','format_count':len(formats),'origin_matches':False,'room_path_matches':False,'video_query_matches':False,'lease_present':False,'native_guard_accepts':False}
    try:
        url=urllib.parse.urlsplit(urllib.parse.urljoin(ORIGIN,formats[0]['url']))
        query=urllib.parse.parse_qs(url.query)
        result['origin_matches']=url.scheme=='https'and url.hostname=='music.kabulcafe.uk'and url.port in(None,443)and not url.username and not url.password and not url.fragment
        result['room_path_matches']=url.path=='/api/app/rooms/'+code+'/video'
        result['video_query_matches']=(query.get('vid')or[None])[0]==vid
        result['lease_present']=bool((query.get('lease')or[''])[0])
    except Exception:pass
    result['native_guard_accepts']=bool(kind=='native'and formats and (not valid_vid or provider=='youtube'and all(result[k]for k in('origin_matches','room_path_matches','video_query_matches','lease_present'))))
    return result


def main():
    base,token=context(APP)
    status,home=request(base,token,'/api/app/salon/home')
    mine=home.get('mine')or{};code=mine.get('code')if isinstance(mine,dict)else None
    require(status==200 and isinstance(code,str)and re.fullmatch(r'[A-Z0-9]{4,8}',code),'OWNER_SALON_UNAVAILABLE')
    print('پاسخ واقعی سالون را می‌خوانم؛ هیچ کد یا سرویسی تغییر نمی‌کند.',flush=True)
    result={'code_changed':False,'service_changed':False,'new_session_created':False,'states':{}}
    for name,server,origin in [('local',base,None),('public_android',ORIGIN,'https://localhost'),('public_ios',ORIGIN,'capacitor://localhost')]:
        status,value=request(server,token,'/api/c/'+code+'?v=-1',origin)
        result['states'][name]=contract(code,value,status)
    print(json.dumps(result,ensure_ascii=False,indent=2),flush=True)


if __name__=='__main__':
    try:main()
    except Exception as error:
        code=str(error)if isinstance(error,RuntimeError)and re.fullmatch('[A-Z_]+',str(error))else 'SALON_RESPONSE_CHECK_FAILED'
        raise SystemExit('STOP: '+code)
