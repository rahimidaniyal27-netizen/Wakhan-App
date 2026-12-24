#!/usr/bin/env bash
# WAKHAN Guard — «هایپر ویژن» v1c: prompt-bank update only (models/hv_text.npz, 285 → 304 prompts).
# Adds cartoon / meme / drawing prompts for drug use (a cartoon frog snorting lines was read as "a man lighting a cigarette")
# plus benign cartoon prompts so ordinary cartoons stay untouched. No code change. Backup first; automatic rollback on any failure.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=06ec038b4acc9f5253a28c3987a66c56101cc925
SHA_NEW=77abc40abab3c93860c38bea2a7c6b6632cc94256477525b3015b5c483ffd4ff
SHA_OLD=85d00a571f0f0a18fc4df78eb0ac421ac117cc0a0f4a787c074e82272bd37017
SHA_WKHYPER=8ce0498c9b180f367d6d6837b9d452e60d9c0cbf50518644309d7aab38d04788
PROMPTS=304
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
sha(){ sha256sum < "$1" 2>/dev/null | cut -d' ' -f1; }
MD="$APP/models"
say "host=$(hostname) bot=$(systemctl is-active $SVC)"
[ -f "$APP/wkhyper.py" ] && [ -f "$MD/siglip2v.onnx" ] && [ -f "$MD/hv_text.npz" ] || { say "${R}FAIL hyper 1 is not installed (wkhyper.py / models missing) — run hyper1 first${N}"; exit 1; }
[ "$(sha "$APP/wkhyper.py")" = "$SHA_WKHYPER" ] || { say "${R}FAIL wkhyper.py on the server is not the hyper 1 version; nothing changed${N}"; exit 1; }
CUR=$(sha "$MD/hv_text.npz")
if [ "$CUR" = "$SHA_NEW" ]; then
  if systemctl is-active --quiet "$SVC"; then say "${G}HYPER1C_LIVE already installed${N}"; exit 0; fi
  say "${R}FAIL new bank already in place but the service is not active — check: journalctl -u $SVC -n 30${N}"; exit 1
fi
[ "$CUR" = "$SHA_OLD" ] || { say "${R}FAIL models/hv_text.npz on the server is not the hyper 1 version; nothing changed${N}"; exit 1; }
TMP=$(mktemp -d); trap 'rm -rf "$TMP"; finish' EXIT
curl --proto '=https' --tlsv1.2 -fsSL --max-time 180 -o "$TMP/hv_text.npz" "$RAW/$CODE_COMMIT/guardap/models/hv_text.npz" && [ "$(sha "$TMP/hv_text.npz")" = "$SHA_NEW" ] || { say "FAIL download/sha hv_text.npz"; exit 1; }
# ---- preflight: the running code with the NEW bank, in a staging copy (nothing in $APP touched yet)
mkdir -p "$TMP/stage/models" && cp -a "$APP"/*.py "$TMP/stage/" && ln -s "$MD/siglip2v.onnx" "$TMP/stage/models/siglip2v.onnx" && cp "$TMP/hv_text.npz" "$TMP/stage/models/hv_text.npz"
chown -R "$OWN" "$TMP"
RED='s/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g; s/AIza[0-9A-Za-z_-]{20,}/<redacted>/g; s/([?&](key|token)=)[^& ]+/\1<redacted>/g'
PF=$(cd "$TMP/stage" && sudo -u "$U" env WK_PROMPTS="$PROMPTS" timeout 240 "$PY" - <<'PYF' 2>&1 | tee "$TMP/pf.log" | grep -E '^PF'
import sys, os, time
sys.path.insert(0, ".")
import numpy as np
z = np.load("models/hv_text.npz")
names, kind = [str(x) for x in z["names"]], [str(x) for x in z["kind"]]
want = int(os.environ.get("WK_PROMPTS", "304"))
print("PF bank=" + ("OK" if len(names) == want and z["vecs"].shape == (want, 768) and len(kind) == want else "FAIL %d" % len(names)))
cart = [n for n in names if "cartoon frog snorting" in n]
print("PF cartoon_prompts=" + ("OK" if cart and kind[names.index(cart[0])] == "pos:drugs" and "a cartoon frog" in names and kind[names.index("a cartoon frog")] == "neg:everyday" else "FAIL"))
import wkhyper
t0 = time.time(); ok = wkhyper.ready(); t1 = time.time()
print("PF vision=" + ("OK load=%.1fs prompts=%d" % (t1 - t0, len(wkhyper._S["txt"][0])) if ok else "FAIL"))
if ok:
    from PIL import Image
    im = Image.fromarray((np.random.default_rng(0).random((320, 240, 3)) * 255).astype("uint8")); im.save("pf.jpg")
    t2 = time.time(); d = wkhyper.analyse("pf.jpg"); ms = (time.time() - t2) * 1000
    print("PF frame_ms=%.0f gore=%.2f drugs=%.2f tobacco=%.2f" % (ms, d["gore"], d["drugs"], d["tobacco"]))
    print("PF noise_clean=" + ("OK" if max(d[c] for c in wkhyper.CATS) < 0.5 else "FAIL"))
    wkhyper.begin(); e = wkhyper.enrich("pf.jpg", {"X": 0.1})
    print("PF enrich=" + ("OK" if "__HV_drugs__" in e and all(isinstance(v, float) for k, v in e.items() if k.startswith("__HV_")) else "FAIL"))
    v = wkhyper.verdict({"__HV_drugs__": .95, "__HV_tobacco__": .05, "__HV_child__": 0.0, "__HV_topi__": 0.0}, {})
    print("PF verdict=" + ("OK" if v and v["cat"] == "drugs" and v["action"] == "delete" else "FAIL"))
    v2 = wkhyper.verdict({"__HV_drugs__": .95, "__HV_tobacco__": .40, "__HV_child__": 0.0, "__HV_topi__": 0.0}, {})
    print("PF tobacco_guard=" + ("OK" if not v2 or v2["action"] != "delete" else "FAIL"))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
for k in bank cartoon_prompts vision noise_clean enrich verdict tobacco_guard; do
  grep -q "PF $k=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL ($k) — nothing changed${N}"; while IFS= read -r l; do say "  $l"; done < <(grep -v '^PF' "$TMP/pf.log" | tail -3 | sed -E "$RED" | cut -c1-160); exit 1; }
done
# ---- install: backup the old bank, put the new one in place, restart, verify, roll back on failure
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-hyper1c-$TS"
mkdir -p "$BK" && cp -a "$MD/hv_text.npz" "$BK/hv_text.npz" && [ "$(sha "$BK/hv_text.npz")" = "$SHA_OLD" ] || { say "${R}FAIL backup; nothing changed${N}"; exit 1; }
rollback(){ cp -a "$BK/hv_text.npz" "$MD/hv_text.npz"; chown "$OWN" "$MD/hv_text.npz"; chmod 644 "$MD/hv_text.npz"; }
trap 'rollback; systemctl restart "$SVC"; say "${R}INTERRUPTED -> rollback${N} backup=$BK"; exit 1' INT TERM
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/hv_text.npz" "$MD/hv_text.npz" || { rollback; say "${R}FAIL install; old bank restored${N}"; exit 1; }
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
systemctl restart "$SVC"
ok=0
for i in $(seq 1 45); do
  sleep 2
  J=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)
  grep -q "Run polling for bot" <<< "$J" && ok=1 && break
  systemctl is-active --quiet "$SVC" || break
done
# the model warms up in a background thread: wait for its own journal line instead of a fixed pause
for i in $(seq 1 45); do journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -E "hyper vision (ready|unavailable)" >/dev/null && break; sleep 2; done; sleep 5
J=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)
trap - INT TERM
TB=$(grep -c Traceback <<< "$J")
HV=$(grep -c "hyper vision ready (siglip2 base/16-256, $PROMPTS prompts, rev 1)" <<< "$J")
HU=$(grep -c "hyper vision unavailable" <<< "$J")
say "journal: polling=$ok tracebacks=$TB hyper_ready_${PROMPTS}=$HV hyper_unavailable=$HU"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$HV" = 1 ] && [ "$HU" = 0 ]; then
  say "${G}HYPER1C_LIVE${N} backup=$BK"
  say "${Y}NEXT: send the cocaine cartoon again to the test group (from a non-admin account) — it should be removed; the cigarette photo must stay${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do say "  $l"; done < <(grep -E "Error|Traceback|hyper" <<< "$J" | tail -6 | sed -E "$RED" | cut -c1-160)
  rollback; systemctl restart "$SVC"; sleep 8
  if [ "$(sha "$MD/hv_text.npz")" = "$SHA_OLD" ]; then say "rollback=$(systemctl is-active $SVC) (old prompt bank restored)"; else say "${R}ROLLBACK_FAILED backup=$BK${N}"; fi
  exit 1
fi
