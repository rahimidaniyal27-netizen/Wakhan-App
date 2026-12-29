#!/usr/bin/env bash
# WAKHAN Guard — two waiting installs in one go, then the state of the protection (read only).
#   1. mini33 (card game and ludo)   2. najwa32 (whispers)   3. counts of the last 7 days, rights of the bot in its groups, errors in the log
# Each installer keeps its own backup and its own rollback; one failing does not touch the other. Part 3 changes nothing. No token, message or name of a member is printed.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
A_C=e6ea2b88c69518eae280d66da25cbe9385dcf32e; A_F=guardap/wakhan-guard-mini33.sh; A_S=4e68cac1007675539d8f820d52c82b354593304f28867dfa6f94c960f746cae1
B_C=9a187cf1e1d1cef17385854c281586e782b4b587; B_F=wakhan-guard-najwa32.sh; B_S=fa3e43563aa7d8d6fe181bdfb657d503c01017370f461bb6a52188b341bd6f1e
Y=$'\e[1;33m'; R=$'\e[1;31m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
WKF=$(mktemp -d /tmp/wkfin1.XXXXXX) && [ -d "$WKF" ] || { say "FAIL temp folder"; exit 1; }
clean(){ case "$WKF" in /tmp/wkfin1.??????) rm -rf -- "$WKF";; esac; }
trap 'clean; finish' EXIT
step(){      # name commit file sha
  if curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 -o "$WKF/$1.sh" "$RAW/$2/$3" && echo "$4  $WKF/$1.sh" | sha256sum -c --quiet -; then
    echo "${Y}$1 …${N}"; bash "$WKF/$1.sh" > "$WKF/$1.out" 2>&1
    say "===== $1"
    while IFS= read -r l; do say "$l"; done < <(sed 's/\x1b\[[0-9;]*m//g' "$WKF/$1.out" | sed -n '/▼▼▼/,/▲▲▲/p' | grep -v '▼▼▼\|▲▲▲' | cut -c1-600)
  else say "===== $1"; say "${R}FAIL download/sha — nothing changed${N}"; fi
}
step mini33 $A_C $A_F $A_S
step najwa32 $B_C $B_F $B_S
echo "${Y}status …${N}"; say "===== status"
OWN=$(stat -c '%U' "$APP/bot.py")
ST=$(cd "$APP" && sudo -u "$OWN" timeout 90 "$APP/venv/bin/python" - <<'PYS' 2>&1 | grep '^ST'
import json, sqlite3, time, urllib.request
now = int(time.time()); c = sqlite3.connect("file:data/wakhan.db?mode=ro", uri=True, timeout=20)
def q(s, a=()):
    try: return c.execute(s, a).fetchall()
    except Exception as e: return [("err:" + str(e)[:40], 0)]
j = lambda r: " ".join("%s=%s" % (k, v) for k, v in r) or "-"
print("ST log_7d", j(q("select kind, count(*) from logs where ts>? group by kind order by 2 desc limit 25", (now - 7 * 86400,))))
print("ST log_24h", j(q("select kind, count(*) from logs where ts>? group by kind order by 2 desc limit 25", (now - 86400,))))
cols = [r[1] for r in q("pragma table_info(wk_review)")]; st = next((x for x in ("state", "status", "done") if x in cols), None)
print("ST reviews", j(q("select %s, count(*) from wk_review group by 1" % st)) if st else "columns=" + ",".join(map(str, cols)))
print("ST decisions", j(q("select label, count(*) from wk_hv_mem group by 1")))
print("ST tabchi bans=%s black=%s watch=%s" % tuple(q("select count(*) from " + t)[0][0] for t in ("wk_tb_bans", "wk_tb_black", "wk_tb_watch")))
print("ST betray cases=%s events=%s backups=%s | join waiting=%s | admins_by_bot=%s" % tuple(q("select count(*) from " + t)[0][0] for t in ("wk_abm_case", "wk_abm_ev", "wk_gbackup", "wk_join", "wk_promoted")))
env = dict(l.split("=", 1) for l in open(".env", encoding="utf-8").read().splitlines() if "=" in l and not l.startswith("#")); tok = env.get("BOT_TOKEN", "").strip().strip("\"'")
def tg(m, **p):
    for base in ("http://127.0.0.1:8081", "https://api.telegram.org"):
        try: return json.load(urllib.request.urlopen(urllib.request.Request("%s/bot%s/%s" % (base, tok, m), data=json.dumps(p).encode(), headers={"Content-Type": "application/json"}), timeout=12)).get("result")
        except urllib.error.HTTPError as e: return {"status": "http%d" % e.code}
        except Exception: continue
    return {"status": "no_answer"}
me = int(tok.split(":")[0]) if ":" in tok else 0; n = 0
for cid, title, paid in q("select chat_id, title, paid_until from groups order by paid_until desc limit 25"):
    if not isinstance(cid, int): print("ST groups", cid); break
    m = tg("getChatMember", chat_id=cid, user_id=me) or {}
    if m.get("status") in ("left", "kicked", "http400", "http403"): continue
    miss = [k[4:] for k in ("can_delete_messages", "can_restrict_members", "can_invite_users", "can_promote_members", "can_pin_messages", "can_change_info", "can_manage_video_chats") if not m.get(k)]; n += 1
    seen = q("select count(*) from logs where chat_id=? and ts>?", (cid, now - 7 * 86400))[0][0]
    print("ST group %s | days=%d | %s | missing=%s | log_7d=%s" % (str(title)[:24], max(0, (int(paid or 0) - now) // 86400), m.get("status"), ",".join(miss) or "none", seen))
print("ST groups_with_bot=%d" % n)
print("ST keys", " ".join("%s=%s" % (k, "yes" if env.get(k, "").strip() else "no") for k in sorted(env) if "GEMINI" in k or "SIGHT" in k or "CAS" in k))
PYS
)
while IFS= read -r l; do say "${l#ST }"; done <<< "${ST:-ST no answer}"
J=$(journalctl -u $SVC --since "24 hours ago" --no-pager -o cat 2>/dev/null)
say "journal_24h lines=$(wc -l <<< "$J") tracebacks=$(grep -c Traceback <<< "$J") warnings=$(grep -c ' WARNING ' <<< "$J") errors=$(grep -c ' ERROR ' <<< "$J")"
while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <(grep -E " (WARNING|ERROR) " <<< "$J" | sed -E 's/^[0-9-]+ [0-9:,]+ //; s/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g; s/-?[0-9]{4,}/N/g; s/([?&](key|token)=)[^& ]+/\1<redacted>/g' | cut -c1-110 | sort | uniq -c | sort -rn | head -12)
say "services guard=$(systemctl is-active $SVC) zemzema=$(systemctl is-active wakhan-zemzema) rev=$(sed -n 's/^MINI_REV *= *\([0-9]*\).*/\1/p' "$APP/wmini.py") najwa=$(sed -n 's/^NAJWA_REV *= *\([0-9]*\).*/\1/p' "$APP/wnajwa.py")"
say "server disk=$(df -h --output=pcent / | tail -1 | tr -d ' ') ram_free=$(free -m | awk '/Mem/{print $7}')MB load=$(cut -d' ' -f1-3 /proc/loadavg) backups=$(ls -d "$APP"/backup-* 2>/dev/null | wc -l) backup_size=$(du -shc "$APP"/backup-* 2>/dev/null | tail -1 | cut -f1)"
