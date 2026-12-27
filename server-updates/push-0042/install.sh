#!/usr/bin/env bash
# WAKHAN — turn on phone notifications (Firebase) on the server.
# The Firebase service key is pasted by the owner into HIS OWN server terminal (nothing is shown while pasting), or is read
# from /root/firebase-key.json. It is checked with Google, stored as private/firebase-key.json (only the service can read it)
# and never printed or sent anywhere else. Setting used: the existing WKA_FCM_KEY in private/app.json (no .env change).
# No database, VPN, Xray or afghan-guard change. Backs up first, rolls back by itself on any failure.
set -u
umask 077
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}
SVC=wakhan-app
L=${WK_L:-http://127.0.0.1:10010}
U=${WK_USER:-musicbot}
IN=${WK_KEY:-/root/firebase-key.json}
TTY=${WK_TTY:-/dev/tty}
TOKEN_URL=${WK_TOKEN_URL:-https://oauth2.googleapis.com/token}
Y='\033[1;33m'; G='\033[1;32m'; R='\033[1;31m'; N='\033[0m'
BK=${WK_BK:-/opt/wakhan-backups}/push42-$(date +%Y%m%d-%H%M%S)
TMP=$(mktemp -d); trap 'rm -rf "$TMP"; { stty echo < "$TTY"; } 2>/dev/null' EXIT
REPORT=(); say(){ REPORT+=("$1"); echo -e "$1"; }
finish(){ echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; for l in "${REPORT[@]}"; do echo -e "$l"; done; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; exit "$1"; }
code(){ curl -s -o /dev/null -m 15 -w '%{http_code}' "$1"; }
push(){ curl -s -m 15 "$L/api/app/config" | python3 -c 'import json,sys
try: print(str(json.load(sys.stdin).get("push")).lower())
except Exception: print("unknown")'; }
C=$A/private/app.json; K=$A/private/firebase-key.json
[ -f "$C" ] || { say "FAIL: private/app.json missing (nothing changed)"; finish 1; }
M0=$(code "$L/api/me"); P0=$(push)
say "before: push $P0, api/me $M0"
[ "$P0" = true ] && { say "STOP: notifications are already on (nothing changed)"; finish 0; }
if [ -f "$IN" ]; then cp "$IN" "$TMP/key"; say "key: read from $IN"
else
  echo -e "${Y}متن فایل Firebase را همین‌جا paste کن و Enter بزن (چیزی دیده نمی‌شود):${N}"
  { stty -echo < "$TTY"; } 2>/dev/null
  while IFS= read -r -t 300 line; do line=${line%$'\r'}; line=${line//$'\e[200~'/}; line=${line//$'\e[201~'/}; printf '%s\n' "$line" >> "$TMP/key"; [[ "$line" =~ ^[[:space:]]*\}[[:space:]]*$ || "$line" =~ ^\{.*\}[[:space:]]*$ ]] && break; done < "$TTY"
  while IFS= read -r -t 1 line; do printf '%s\n' "$line" >> "$TMP/key"; done < "$TTY"  # the rest of a paste must not reach the shell
  { stty echo < "$TTY"; } 2>/dev/null
  say "key: pasted"
fi
OUT=$(python3 - "$TMP/key" "$TOKEN_URL" <<'PYEOF'
import base64, json, re, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
def stop(t): print('STOP: ' + t); sys.exit(1)
# phones and terminals can wrap lines, change quotes or add control codes while copying: read the needed fields from such text
raw = open(sys.argv[1], encoding='utf-8-sig', errors='replace').read()
t = re.sub(r'\x1b\[[0-9;?]*[~A-Za-z]', '', raw).translate({0x201c: '"', 0x201d: '"', 0x201e: '"', 0x2018: "'", 0x2019: "'", 0xa0: ' ', 0x200b: None})
t = re.sub(r'[\x00-\x09\x0b-\x1f\x7f]', '', t)
try: k = json.loads(t[t.index('{'):t.rindex('}') + 1])
except Exception:
    f = lambda n: re.sub(r'\s', '', (re.search('"' + n + r'"\s*:\s*"([^"]*)"', t) or [0, ''])[1])
    k = {n: f(n) for n in ('type', 'project_id', 'private_key_id', 'client_email', 'client_id', 'auth_uri', 'token_uri')}
    m = re.search(r'-----BEGIN\s+PRIVATE\s+KEY-----(.*?)-----END\s+PRIVATE\s+KEY-----', t, re.S)
    if m:
        body = re.sub(r'\\n|\s', '', m[1])
        k['private_key'] = '-----BEGIN PRIVATE KEY-----\n' + '\n'.join(body[i:i + 64] for i in range(0, len(body), 64)) + '\n-----END PRIVATE KEY-----\n'
    missing = [n for n in ('type', 'project_id', 'private_key', 'client_email') if not k.get(n)]
    if missing and 'project_info' not in t:
        stop('the text is not complete: %d characters in %d lines, missing: %s' % (len(raw), raw.count('\n'), ', '.join(missing)))
    if 'project_info' in t: k = {'project_info': 1}
if not isinstance(k, dict): stop('this is not a Firebase key file')
if 'project_info' in k: stop('this is google-services.json (for the app); the server needs the service account key')
if k.get('type') != 'service_account' or not all(isinstance(k.get(x), str) and k[x] for x in ('project_id', 'client_email', 'private_key')):
    stop('this is not a service account key')
b = lambda v: base64.urlsafe_b64encode(v).rstrip(b'=')
now = int(time.time())
head = b(b'{"alg":"RS256","typ":"JWT"}') + b'.' + b(json.dumps({'iss': k['client_email'], 'aud': sys.argv[2], 'iat': now, 'exp': now + 600,
    'scope': 'https://www.googleapis.com/auth/firebase.messaging'}).encode())
with tempfile.NamedTemporaryFile() as d:
    d.write(head); d.flush()
    r = subprocess.run(['openssl', 'dgst', '-sha256', '-sign', '/dev/stdin', d.name], input=k['private_key'].encode(), capture_output=True)
if r.returncode: stop('the private key inside the file is damaged')
body = urllib.parse.urlencode({'grant_type': 'urn:ietf:params:oauth:grant-type:jwt-bearer', 'assertion': (head + b'.' + b(r.stdout)).decode()}).encode()
try: ok = 'access_token' in json.load(urllib.request.urlopen(sys.argv[2], body, timeout=20))
except urllib.error.HTTPError as e: stop('Google refused this key (%d)' % e.code)
except Exception: stop('Google could not be reached')
if not ok: stop('Google gave no access')
json.dump(k, open(sys.argv[1], 'w'), indent=2)
print('key checked with Google: ok, project ' + k['project_id'])
PYEOF
)
RC=$?; say "${OUT:-STOP: key check failed}"
[ $RC = 0 ] || { say "(nothing changed)"; finish 1; }
mkdir -p "$BK" && cp -a "$C" "$BK/app.json" && { [ ! -f "$K" ] || cp -a "$K" "$BK/firebase-key.json"; } || { say "FAIL: backup (nothing changed)"; finish 1; }
say "backup: $BK"
restore(){ cp -a "$BK/app.json" "$C"; if [ -f "$BK/firebase-key.json" ]; then cp -a "$BK/firebase-key.json" "$K"; else rm -f "$K"; fi; }
rollback(){ say "${R}ROLLBACK: $1${N}"; restore; systemctl restart "$SVC"; sleep 6
  say "after rollback: service $(systemctl is-active $SVC), api/me $(code "$L/api/me")"; finish 1; }
install -m 600 -o "$U" -g "$U" "$TMP/key" "$K" || { restore; say "FAIL: key could not be stored (restored)"; finish 1; }
python3 - "$C" "$K" <<'PYEOF' || { restore; say "FAIL: setting could not be saved (restored)"; finish 1; }
import json, os, sys
p, key = sys.argv[1:]
st = os.stat(p); d = json.load(open(p))
if not isinstance(d.get('env'), dict): sys.exit(3)
d['env']['WKA_FCM_KEY'] = key
t = p + '.new'
with open(t, 'w') as f: json.dump(d, f); f.flush(); os.fsync(f.fileno())
os.chmod(t, st.st_mode & 0o777); os.chown(t, st.st_uid, st.st_gid); os.replace(t, p)
PYEOF
systemctl restart "$SVC"; ok=0
for i in $(seq 1 25); do sleep 1; [ "$(code "$L/api/me")" = "$M0" ] && { ok=1; break; }; done
[ "$(systemctl is-active $SVC)" = active ] || rollback "service not active"
[ $ok = 1 ] || rollback "api/me changed"
P1=$(push); [ "$P1" = true ] || rollback "push is still $P1"
say "after: push true, api/me $M0"
[ -f "$IN" ] && say "NOTE: you can now delete $IN"
say "${G}DONE — the server can send phone notifications${N}"
finish 0
