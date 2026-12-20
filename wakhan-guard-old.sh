#!/usr/bin/env bash
# WAKHAN Guard — read-only look at the OLD guard bot on the Oracle server (/home/ubuntu/wakhan, @WakhanGuardBot).
# Changes NOTHING: the running bot keeps running; nothing is stopped, edited or installed.
# Prints a summary (files, commands, features, database, settings KEY NAMES only) and sends a copy of the
# source code (only .py/.json/.md/.txt/.html, tokens and keys masked, no .env, no sessions, no venv)
# to the bot owner's Telegram through @WakhanGuardBot itself. No token, key or password is printed.
set -u
Y=$'\e[1;33m'; N=$'\e[0m'
say(){ printf '%s\n' "$*"; }
SRC=/home/ubuntu/wakhan
say "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
say "OLDG $(date -u +%FT%TZ) host=$(hostname)"
[ -d "$SRC" ] || { say "FAIL no $SRC"; say "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; exit 1; }
say "service=$(systemctl is-active wakhan-guard 2>/dev/null) since=$(systemctl show -p ActiveEnterTimestamp --value wakhan-guard 2>/dev/null | cut -c1-24) mem=$(systemctl show -p MemoryCurrent --value wakhan-guard 2>/dev/null)"
say "arch=$(uname -m) ram_total=$(free -m | awk '/Mem:/{print $2}')MB"

python3 - "$SRC" <<'PY'
import io, json, os, re, sys, tarfile, time, urllib.parse, urllib.request
src = sys.argv[1]
SKIP_DIR = re.compile(r"(^|/)(\.[^/]+|venv[^/]*|__pycache__|node_modules|site-packages|logs?|backups?|data|sessions?|media|cache|tmp)(/|$)")
KEEP = (".py", ".json", ".md", ".txt", ".html", ".css", ".js", ".toml", ".cfg", ".ini", ".service", ".yml", ".yaml", ".sql")
TOK = re.compile(r"\b\d{6,12}:[A-Za-z0-9_-]{30,}\b")
SECRETS = re.compile(r"(?i)((?:token|secret|password|passwd|api[_-]?hash|api[_-]?key|private[_-]?key|mongo[_a-z]*uri|database_url|dsn)\s*[:=]\s*)(['\"]?)[^'\"\s,}]{6,}")
URI = re.compile(r"((?:mongodb(?:\+srv)?|postgres(?:ql)?|redis|mysql)://)[^@\s'\"]+@")
def clean(t):
    t = TOK.sub("<TOKEN>", t)
    t = SECRETS.sub(lambda m: m.group(1) + m.group(2) + "<HIDDEN>", t)
    return URI.sub(r"\1<cred>@", t)

files, env_keys, tokens, owner = [], set(), set(), ""
for dp, dn, fn in os.walk(src):
    rel = os.path.relpath(dp, src)
    if rel != "." and SKIP_DIR.search(rel):
        dn[:] = []; continue
    for f in fn:
        p = os.path.join(dp, f)
        try:
            size = os.path.getsize(p)
        except OSError:
            continue
        if f.endswith(".env") or f == ".env" or f.endswith((".py", ".json", ".ini", ".cfg", ".toml")):
            try:
                txt = open(p, errors="ignore").read() if size < 400_000 else ""
            except Exception:
                txt = ""
            tokens.update(TOK.findall(txt))
            for m in re.finditer(r"(?m)^\s*(?:export\s+)?([A-Z][A-Z0-9_]{2,40})\s*=", txt):
                if f.endswith(".env") or f == ".env":
                    env_keys.add(m.group(1))
            m = re.search(r"(?m)^\s*(?:export\s+)?(?:OWNER_ID|ADMIN_ID|OWNER|SUDO_ID|BOT_OWNER)\s*=\s*['\"]?(\d{5,15})", txt)
            if m and not owner:
                owner = m.group(1)
        if f.endswith(KEEP) and size < 600_000 and not f.endswith(".env"):
            files.append((os.path.relpath(p, src), size))

py = [f for f in files if f[0].endswith(".py")]
lines = 0
blob = ""
for f, _ in py:
    try:
        t = open(os.path.join(src, f), errors="ignore").read()
    except Exception:
        continue
    lines += t.count("\n"); blob += t + "\n"
print(f"files={len(files)} py={len(py)} py_lines={lines} env_keys={','.join(sorted(env_keys)) or '-'}")
print("biggest: " + ", ".join(f"{f}({os.path.getsize(os.path.join(src, f)) // 1024}KB)" for f, _ in sorted(py, key=lambda x: -x[1])[:8]))
libs = sorted(set(re.findall(r"(?m)^\s*(?:from|import)\s+([A-Za-z_][\w]*)", blob)) - {"os", "re", "sys", "json", "time", "asyncio",
       "logging", "typing", "datetime", "pathlib", "random", "math", "io", "functools", "collections", "dataclasses",
       "hashlib", "base64", "string", "itertools", "html", "traceback", "contextlib", "subprocess", "shutil", "uuid", "enum",
       "urllib", "tempfile", "signal", "threading", "copy", "secrets", "inspect", "glob", "textwrap", "zoneinfo", "decimal"})
print("libs: " + ",".join(libs)[:300])
db = sorted(set(re.findall(r"\b(sqlite3|aiosqlite|motor|pymongo|asyncpg|psycopg2?|redis|tortoise|sqlalchemy|peewee)\b", blob)))
print("database: " + (",".join(db) or "-"))
nsfw = sorted(set(re.findall(r"(?i)\b(nudenet|opennsfw2?|nsfw_detector|nsfw_model|falconsai|clip|onnxruntime|tensorflow|torch|sightengine|deepai|moderatecontent|google.cloud.vision|rekognition|openai)\b", blob)))
print("anti_porn_tech: " + (",".join(nsfw) or "none"))
cmds = sorted(set(re.findall(r"Command\(\s*['\"]([\w]+)['\"]", blob)) | set(re.findall(r"commands?\s*=\s*\[?['\"]([\w]+)['\"]", blob)))
print(f"slash_commands({len(cmds)}): " + " ".join(cmds)[:400])
fa = sorted(set(w for w in re.findall(r"['\"]([\u0600-\u06FF][\u0600-\u06FF\u200c ]{1,24})['\"]", blob)
                if len(w.split()) <= 3))
words = [w for w in fa if re.search(r"(بن|سکوت|اخطار|قفل|باز|حذف|پاک|پین|خوش|قوانین|ترفیع|عزل|ادمین|تنظیم|کپچا|فلود|لینک|ضد|پنل|اشتراک|کریدیت|زبان|آمار|گزارش)", w)]
print(f"dari_words({len(words)}): " + " | ".join(words[:60])[:700])
feats = {k: bool(re.search(v, blob, re.I)) for k, v in {
    "webapp/miniapp": r"web_?app|WebAppInfo|aiohttp\.web|fastapi|flask", "payments": r"invoice|payment|usdt|ton\b|stars|card",
    "captcha": r"captcha|کپچا", "antiflood": r"flood|فلود", "warn": r"warn|اخطار", "locks": r"lock|قفل",
    "welcome": r"welcome|خوش", "anti_porn": r"porn|nsfw|nud|پورن", "subscription": r"subscri|اشتراک|expire|credit|کریدیت",
    "i18n_pashto": r"pashto|پښتو|پشتو", "voice_mafia_game": r"mafia|مافیا"}.items()}
print("features: " + " ".join(f"{k}={'yes' if v else 'no'}" for k, v in feats.items()))

# who is the bot (token never printed)
me = None
for t in tokens:
    try:
        r = json.loads(urllib.request.urlopen(f"https://api.telegram.org/bot{t}/getMe", timeout=10).read())
        u = r.get("result") or {}
        if (u.get("username") or "").lower() == "wakhanguardbot":
            me = (t, u); break
    except Exception:
        continue
if not me:
    print("SENT=skip (bot token not found in the source)"); sys.exit(0)
tok, u = me
print(f"bot=@{u['username']} id={u['id']} privacy_off={u.get('can_read_all_group_messages')}")
if not owner:
    print("SENT=skip (owner id not found in the old settings)"); sys.exit(0)

# pack the cleaned source and send it to the owner (one file, through the bot itself)
buf = io.BytesIO()
with tarfile.open(fileobj=buf, mode="w:gz") as tf:
    for f, _ in sorted(files):
        try:
            data = clean(open(os.path.join(src, f), errors="ignore").read()).encode()
        except Exception:
            continue
        ti = tarfile.TarInfo("wakhan-guard-old/" + f); ti.size = len(data); ti.mtime = int(time.time())
        tf.addfile(ti, io.BytesIO(data))
body = buf.getvalue()
bnd = "----wk" + str(int(time.time()))
parts = []
for k, v in (("chat_id", owner), ("caption", "کد قبلی ربات محافظ (توکن‌ها و کلیدها پوشانده شده). این فایل را برای Claude بفرست.")):
    parts.append(f"--{bnd}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
parts.append(f"--{bnd}\r\nContent-Disposition: form-data; name=\"document\"; filename=\"wakhan-guard-old.tgz\"\r\n"
             f"Content-Type: application/gzip\r\n\r\n".encode() + body + f"\r\n--{bnd}--\r\n".encode())
req = urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendDocument", data=b"".join(parts),
                             headers={"Content-Type": f"multipart/form-data; boundary={bnd}"})
try:
    ok = json.loads(urllib.request.urlopen(req, timeout=60).read()).get("ok")
    print(f"SENT={'ok' if ok else 'fail'} size={len(body) // 1024}KB to=...{owner[-3:]}")
except Exception as e:
    print("SENT=FAIL " + type(e).__name__ + " (did the owner press /start in @WakhanGuardBot?)")
PY
say "OLDG_DONE"
say "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
