#!/usr/bin/env bash
# WAKHAN Guard — read-only scan before building version 0.1.
# Finds the old guard bot (built earlier with ChatGPT), its bot username, and what the server offers.
# Changes NOTHING: no restart, no stop, no edit, no install. Prints no token, key or password
# (bot tokens are masked; for .env files only the KEY NAMES are listed, never values).
set -u
Y=$'\e[1;33m'; N=$'\e[0m'
say(){ printf '%s\n' "$*"; }
mask(){ sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<token>/g; s/(mongodb(\+srv)?:\/\/)[^@ ]+@/\1<cred>@/g; s/([?&](key|token|secret|password)=)[^& ]+/\1<hidden>/Ig'; }
SKIP='/\.claude|/\.local/|wakhan-musicbot|wakhan-app-|xray|wakhan-sub|/proc/|node_modules|site-packages|/\.cache/|venv[0-9]*/|/\.git/'

say "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
say "GSCAN $(date -u +%FT%TZ) host=$(hostname)"

# ---- 1. services that look like a guard / group bot (state only; nothing is started or stopped)
say "[services]"
systemctl list-unit-files --type=service --no-legend 2>/dev/null | awk '{print $1}' \
 | grep -iE 'guard|protect|mohafez|antiporn|nsfw|group|gp-|grp|manager|afghan' | while read -r u; do
  st=$(systemctl is-active "$u" 2>/dev/null); en=$(systemctl is-enabled "$u" 2>/dev/null)
  usr=$(systemctl show -p User --value "$u" 2>/dev/null); wd=$(systemctl show -p WorkingDirectory --value "$u" 2>/dev/null)
  ex=$(systemctl show -p ExecStart --value "$u" 2>/dev/null | grep -oE 'path=[^ ;]+|argv\[\]=[^;]+' | head -2 | tr '\n' ' ' | cut -c1-150)
  since=$(systemctl show -p ActiveEnterTimestamp --value "$u" 2>/dev/null | cut -c1-24)
  say "  $u  active=$st enabled=$en user=${usr:-root} wd=${wd:--}  since=${since:--}"
  say "    exec: $ex" | mask
done

# ---- 2. folders that look like a bot project (names only)
say "[folders]"
find /opt /root /home /srv /var/www -maxdepth 3 -type d 2>/dev/null \
 | grep -iE 'guard|protect|mohafez|antiporn|nsfw|group|grp|bot' | grep -vE "$SKIP" | head -30 | sed 's/^/  /'

# ---- 3. python projects that import a Telegram library (outside the music bot, app and xray)
say "[telegram python projects]"
grep -rlE --include='*.py' '^\s*(from|import)\s+(aiogram|telebot|telegram|pyrogram|telethon|kurigram)' \
  /opt /root /home /srv 2>/dev/null | grep -vE "$SKIP" \
  | grep -vE '/(aiogram|telebot|telegram|pyrogram|telethon|kurigram|pyrogram_patch)/|/lib/python|dist-packages|/\.claude/|/dl/' \
  | xargs -r -n1 dirname | while read -r d; do
      top=$d; while [ "$(dirname "$top")" != "/" ] && ls "$(dirname "$top")"/*.py >/dev/null 2>&1; do top=$(dirname "$top"); done; echo "$top"
    done | sort | uniq -c | sort -rn | head -12 | while read -r n top; do
  py=$(find "$top" -name '*.py' -not -path '*/venv*' -not -path '*site-packages*' 2>/dev/null | wc -l)
  ln=$(find "$top" -name '*.py' -not -path '*/venv*' -not -path '*site-packages*' -print0 2>/dev/null | xargs -0 -r cat 2>/dev/null | wc -l)
  lib=$(grep -rhoE --include='*.py' '^\s*(from|import)\s+(aiogram|telebot|telegram|pyrogram|telethon)' "$top" 2>/dev/null | awk '{print $2}' | cut -d. -f1 | sort -u | tr '\n' ',' )
  ai=$(grep -rlIE --include='*.py' -i 'nudenet|opennsfw|nsfw|tensorflow|onnxruntime|torch|porn' "$top" 2>/dev/null | grep -v site-packages | wc -l)
  db=$(grep -rhoIE --include='*.py' 'sqlite3|aiosqlite|pymongo|motor|asyncpg|psycopg|redis' "$top" 2>/dev/null | sort -u | tr '\n' ',')
  mt=$(find "$top" -name '*.py' -not -path '*/venv*' -printf '%TY-%Tm-%Td\n' 2>/dev/null | sort | tail -1)
  say "  $top  py_files=$py lines=$ln lib=${lib%,} db=${db%,} nsfw_files=$ai last_change=$mt"
  ls -1 "$top" 2>/dev/null | head -25 | tr '\n' ' ' | cut -c1-240 | sed 's/^/    files: /'; echo
  for e in "$top"/.env "$top"/*.env "$top"/config*.py "$top"/settings*.py; do
    [ -f "$e" ] || continue
    keys=$(grep -oE '^\s*(export\s+)?[A-Z][A-Z0-9_]{2,40}\s*=' "$e" 2>/dev/null | sed -E 's/^\s*(export\s+)?//; s/\s*=$//' | sort -u | tr '\n' ',')
    say "    $(basename "$e") keys: ${keys%,}"
  done
done

# ---- 4. bot identity: getMe with a token found in those projects (token never printed)
say "[bots]"
python3 - <<'PY' 2>/dev/null | mask
import json, os, re, glob, urllib.request
skip = re.compile(r"wakhan-musicbot|wakhan-app-|xray|site-packages|venv")
pat = re.compile(r"\b(\d{6,12}:[A-Za-z0-9_-]{30,})\b")
seen = {}
for root in ("/opt", "/root", "/home", "/srv"):
    for dp, dn, fn in os.walk(root):
        if skip.search(dp) or dp.count("/") > 6:
            dn[:] = []; continue
        for f in fn:
            if not (f.endswith((".env", ".py", ".json", ".ini", ".toml", ".cfg", ".txt")) or f == ".env"):
                continue
            p = os.path.join(dp, f)
            try:
                if os.path.getsize(p) > 300_000: continue
                for t in pat.findall(open(p, errors="ignore").read()):
                    seen.setdefault(t, set()).add(dp)
            except Exception:
                pass
mine = set()
try:
    for l in open("/opt/wakhan-musicbot/data/secrets.env"):
        m = pat.search(l)
        if m: mine.add(m.group(1))
except Exception:
    pass
if not seen:
    print("  no bot token found outside the music bot")
for t, dirs in list(seen.items())[:8]:
    tag = " (= music bot)" if t in mine else ""
    try:
        r = json.loads(urllib.request.urlopen(f"https://api.telegram.org/bot{t}/getMe", timeout=10).read())
        u = r.get("result", {})
        print(f"  @{u.get('username')} id={u.get('id')} name={u.get('first_name')!r} groups={u.get('can_join_groups')} "
              f"reads_all={u.get('can_read_all_group_messages')} in={','.join(sorted(dirs))[:120]}{tag}")
    except Exception as e:
        print(f"  token_in={','.join(sorted(dirs))[:120]} getMe=FAIL {type(e).__name__}{tag}")
PY

# ---- 5. what the new bot can use on this server
say "[server]"
say "  python3=$(python3 -V 2>&1 | cut -d' ' -f2)  py313=$(command -v python3.13 >/dev/null && echo yes || echo no)  uv=$([ -x /opt/wakhan-musicbot/bin/uv ] && /opt/wakhan-musicbot/bin/uv --version 2>/dev/null | cut -d' ' -f2 || echo no)"
say "  mongod=$(mongod --version 2>/dev/null | head -1 | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' || echo no) mongo_active=$(systemctl is-active mongod 2>/dev/null) dbs_named_guard=$(mongosh --quiet --eval 'db.adminCommand({listDatabases:1}).databases.map(d=>d.name).filter(n=>/guard|group|bot/i.test(n)).join(",")' 2>/dev/null || echo '?')"
say "  ram_free=$(free -m | awk '/Mem:/{print $7}')MB disk_free=$(df -h / | awk 'NR==2{print $4}') load=$(cut -d' ' -f1-3 /proc/loadavg) cores=$(nproc)"
say "  port10030=$(ss -ltn 2>/dev/null | grep -q ':10030 ' && echo busy || echo free)  user_wkguard=$(id wkguard >/dev/null 2>&1 && echo exists || echo none)  /opt/wakhan-guard=$([ -e /opt/wakhan-guard ] && echo exists || echo none)"
say "  ffmpeg=$(command -v ffmpeg >/dev/null && ffmpeg -version 2>/dev/null | head -1 | cut -d' ' -f3 || echo no)"
say "GSCAN_DONE"
say "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
