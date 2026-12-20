#!/usr/bin/env bash
# Wakhan Music — read-only scan of Afghan live radio streams (for the «رادیو زنده» feature).
# Asks the public radio-browser.info directory for Afghan / Dari / Pashto stations, then listens to each
# stream for a few seconds with ffmpeg (sound present? how loud? which codec?). Changes NOTHING on the server.
set -uo pipefail
APP=/opt/wakhan-musicbot
V4="$APP/venv4"
Y=$'\e[1;33m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
finish(){
  echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
  printf '%s\n' "${out[@]}"
  echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
}
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run as root"; exit 1; }
[ -x "$V4/bin/python" ] || { say "FAIL no venv4"; exit 1; }
command -v ffmpeg >/dev/null || { say "FAIL no ffmpeg"; exit 1; }

RES=$(cd /tmp && sudo -u wkmusic timeout 300 "$V4/bin/python" -I - <<'PY' 2>&1 | tail -60
import json, re, subprocess, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

HOSTS = ["de1.api.radio-browser.info", "fi1.api.radio-browser.info", "de2.api.radio-browser.info"]
UA = {"User-Agent": "WakhanMusic/1.0 (radio scan)"}
QUERIES = [dict(countrycode="AF"), dict(language="dari"), dict(language="pashto"), dict(tag="afghan"),
           dict(name="afghan"), dict(name="srood"), dict(name="hamasa"), dict(name="ariana"), dict(name="watandar"),
           dict(name="azadi"), dict(name="kabul"), dict(tag="afghanistan")]


def api(params):
    q = dict(params, hidebroken="true", order="clickcount", reverse="true", limit="60")
    for h in HOSTS:
        try:
            req = urllib.request.Request(f"https://{h}/json/stations/search?" + urllib.parse.urlencode(q), headers=UA)
            with urllib.request.urlopen(req, timeout=12) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception:  # noqa: BLE001
            continue
    return None


seen, rows, dead_api = set(), [], 0
for p in QUERIES:
    res = api(p)
    if res is None:
        dead_api += 1
        continue
    for s in res:
        u = (s.get("url_resolved") or s.get("url") or "").strip()
        if not u.startswith(("http://", "https://")) or u in seen:
            continue
        seen.add(u)
        rows.append(s)
print(f"API found={len(rows)} failed_queries={dead_api}")
rows.sort(key=lambda s: -int(s.get("clickcount") or 0))
rows = rows[:45]


def listen(s):
    u = (s.get("url_resolved") or s.get("url")).strip()
    try:
        p = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-rw_timeout", "10000000", "-t", "8", "-i", u,
                            "-vn", "-af", "volumedetect", "-f", "null", "-"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=25)
        err = p.stderr
    except subprocess.TimeoutExpired:
        return s, "TIMEOUT", None, ""
    except Exception as e:  # noqa: BLE001  one odd station never stops the scan
        return s, "ERR-" + type(e).__name__, None, ""
    mv = re.search(r"mean_volume:\s*(-?[\d.]+) dB", err)
    a = re.search(r"Audio:\s*([a-z0-9_]+)[^\n]*?(\d+) kb/s", err) or re.search(r"Audio:\s*([a-z0-9_]+)", err)
    codec = (a.group(1) + ("/" + a.group(2) if a.lastindex and a.lastindex >= 2 else "")) if a else "?"
    if mv is None:
        return s, "FAIL", None, codec
    return s, "OK", float(mv.group(1)), codec


with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(listen, rows))
ok = 0
for i, (s, st, mv, codec) in enumerate(res, 1):
    if st == "OK" and mv is not None and mv > -50:
        ok += 1
        mark = "OK"
    elif st == "OK":
        mark = "SILENT"
    else:
        mark = st
    name = re.sub(r"\s+", " ", (s.get("name") or "?")).strip()[:40]
    tags = (s.get("tags") or "")[:40]
    lang = (s.get("language") or "")[:20]
    u = (s.get("url_resolved") or s.get("url")).strip()
    print(f"RS{i:02d} {mark} {'' if mv is None else f'{mv:.0f}dB'} {codec} c={s.get('clickcount')} "
          f"cc={s.get('countrycode')} lang={lang} tags={tags} | {name} | {u[:150]}")
print(f"SCAN_DONE tested={len(res)} playing={ok}")
PY
)
while IFS= read -r l; do say "$l"; done <<< "$RES"
