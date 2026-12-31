#!/usr/bin/env bash
# WAKHAN Guard — read only. How well Hyper Vision really works on this server: engines, what it removed, what people said about it, what it missed (taught by hand), what it
# could not read, the settings of the groups, and which kinds of media reach it. Changes nothing. No key, token, message, name or id of a person or a group is printed.
set -uo pipefail
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
Y=$'\e[1;33m'; N=$'\e[0m'
RED='s/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g; s/AIza[0-9A-Za-z_-]{20,}/<redacted>/g; s/-?\b[0-9]{8,}\b/N/g'
echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
trap 'echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"' EXIT
[ "$(id -u)" = 0 ] || { echo "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { echo "FAIL wrong server"; exit 1; }
cd "$APP" || exit 1
{
echo "bot=$(systemctl is-active $SVC) mini=$(sed -n 's/^MINI_REV = //p' wmini.py) hyper=$(sed -n 's/^HYPER_REV = //p' wkhyper.py) help=$(grep -c 'چهار نکته' whelp.py) load=$(cut -d' ' -f1-3 /proc/loadavg) cores=$(nproc)"
sha256sum wkhyper.py wkvision.py wteach.py nsfw.py bot.py wmedia_review.py 2>/dev/null | awk '{print "S",$2,substr($1,1,16)}'
echo "key names that are filled (names only): $(sed -nE 's/^((GEMINI|GOOGLE|SIGHT|SE_|AI_)[A-Z_0-9]*)=..+$/\1/p' .env | tr '\n' ' ')"
ls -la models 2>/dev/null | awk 'NR>1&&$5>1000{print "M",$9,int($5/1048576)"MB"}'
echo "## log, 7 days"
J=$(journalctl -u $SVC --since "7 days ago" --no-pager -o cat 2>/dev/null | grep -E "hyper|nsfw|media|gemini|sightengine|vision")
for p in "hyper vision ready" "hyper vision unavailable" "second opinion ready" "second opinion unavailable" "hyper: media unreadable" "second opinion: media unreadable" "hyper frame failed" "second opinion failed" "hyper branch" "hyper teach" "hyper punish"; do echo "n[$p]=$(grep -cF -- "$p" <<< "$J")"; done
grep -E "WARNING|ERROR|unreadable" <<< "$J" | sed -E 's/^[0-9: ,-]+//' | cut -c1-140 | sort | uniq -c | sort -rn | head -14
echo "## numbers"
sudo -u "$(stat -c %U bot.py)" venv/bin/python - <<'PY' 2>&1 | cut -c1-220
import sqlite3, json, time, collections
c = sqlite3.connect("file:data/wakhan.db?mode=ro", uri=True, timeout=20); now = int(time.time())
def q(s, *a):
    try: return c.execute(s, a).fetchall()
    except Exception as e: return [("ERR", type(e).__name__)]
for d in (7, 30):
    print("review %dd:" % d); [print("  R", *r) for r in q("select action, status, count(*) from wk_review where ts>=? group by 1,2 order by 3 desc limit 40", now - d * 86400)]
print("waiting:", q("select count(*), cast((?-min(ts))/86400 as int) from wk_review where status in ('open','gray')", now))
print("logs 30d:"); [print("  L", *r) for r in q("select kind, count(*) from logs where ts>=? and (kind like 'hv%' or kind like 'porn%' or kind like 'drug%') group by 1 order by 2 desc limit 30", now - 30 * 86400)]
print("taught:"); [print("  T", *r) for r in q("select cat, state, count(*) from wk_teach_log group by 1,2 order by 3 desc")]
print("remembered files:", q("select cat, count(*) from wk_teach group by 1"))
print("clean by hand:", q("select count(*) from wakhan_clean_media"))
K = ("hv_gore", "hv_violence", "hv_child", "hv_animal", "hv_drugs", "hv_weapon", "hv_hate", "hv_selfharm", "porn", "porn_level", "porn_action", "hyper", "graphic_violence"); cnt = {k: collections.Counter() for k in K}; n = 0
for (t,) in q("select name from sqlite_master where type='table' and name like '%group%'"):
    for r in q('select * from "%s"' % t):
        for v in r:
            if isinstance(v, str) and v[:1] == "{":
                try: g = json.loads(v)
                except Exception: continue
                s = g.get("s") if isinstance(g.get("s"), dict) else g
                if isinstance(s, dict) and len(s) > 5:
                    n += 1
                    for k in K: cnt[k][str(s.get(k, "default"))[:12]] += 1
                    break
print("groups read:", n); [print("  G", k, dict(cnt[k])) for k in K]
PY
echo "## which media reach it"
show(){ awk -v f="$2" '$0 ~ "^(async )?def "f"\\("{p=1;print FILENAME; } p{print FNR": "$0; n++} p&&n>1&&(/^$/||n>'"$3"'){exit}' "$1" | cut -c1-200; }
show bot.py media_of 45
awk '/def media_pipeline\(/{p=1} p{print FNR": "$0; if(++n>70) exit}' bot.py | cut -c1-190
grep -nE "media_pipeline\(|edited_message|get_user_profile_photos|get_custom_emoji_stickers|m\.link_preview|external_reply|\.story|paid_media|chat_photo" *.py | grep -v "^wmini\|^wkmini" | cut -c1-180 | head -40
grep -nE "^(async )?def |^[A-Z_]+ *= *[0-9(\"]" nsfw.py | cut -c1-150 | head -70
} 2>&1 | sed -E "$RED"
