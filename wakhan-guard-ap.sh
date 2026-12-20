#!/usr/bin/env bash
# WAKHAN Guard — stronger anti-porn on the Oracle server (/home/ubuntu/wakhan, service wakhan-guard).
# Adds: NudeNet 640m (big body-part detector) + Marqo 384 (whole image) + Freepik EVA-02 448 (severity),
# all local ONNX (nothing uploaded). Touches only: models/, wkvision.py (new) and 4 small edits in nsfw.py.
# Backup first; any failure (download, hash, preflight, start) restores the old files and restarts the old bot.
set -uo pipefail
trap '' HUP          # a dropped SSH connection must not stop the script half-way
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
CODE_COMMIT=f44661ccb7809341cd57087d6c93aa4442bad2f3
MODEL_COMMIT=b8613e811c6c8107b3c9d5fd7ea120a58c811b4e
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
SHA_BIG=04fe3d77980780c1f8297dc6d7f942fd5b3abe6942a188f742a85241e4f634eb
SHA_EVA=464940fdcac5b082d2d7631045a3b295f45ab3f6e866c208c9457b4b169db8ec
MODEL8_COMMIT=0506c7493ba6569bd61289cd446fea71baf113e2
SHA_EVA8=72a172b8a0568d756c3b8c03a1770eecf0475b5a2340d28797d6b6fe340aaf40
SHA_MARQO=87da600ed6720421055965ec72f978ed80ce4a0edee493352aec0928f2c54b94
SHA_WKV=6856b0b705849986f6d3bdf0e767863c3b1ad12a69cb88b5401e604020ba44ca
SHA_OCR=8776c762610154f35bcf1170c87523f74fd4e0a95a8feafee622085270c323c6
SHA_PATCH2=fca7b5d71f294137cf88a0ce33901ab4b5a2420be3fac6a4f17cf838cda1e519
SHA_PATCH=c99e82416f1e6122b03540e5a6cb55b5883e419db4a32d1dc8b47cfe033578e0
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname)); run on afg-vpn-vcn"; exit 1; }
[ -f "$APP/nsfw.py" ] && [ -x "$APP/venv/bin/python" ] || { say "FAIL $APP layout not found"; exit 1; }
PY="$APP/venv/bin/python"
OWN=$(stat -c '%U:%G' "$APP/nsfw.py")
say "host=$(hostname) service=$(systemctl is-active $SVC) ram_free=$(free -m | awk '/Mem:/{print $7}')MB"

# ---- 1. models (download once, verify every byte) ------------------------------------------------
MD="$APP/models"; mkdir -p "$MD"
get(){ # get <dest> <sha> <url> [<url2>]
  local dest=$1 sha=$2; shift 2
  if [ -f "$dest" ] && echo "$sha  $dest" | sha256sum -c --quiet - 2>/dev/null; then return 0; fi
  for u in "$@"; do
    curl --proto '=https' --tlsv1.2 -fsSL --max-time 900 -o "$dest.part" "$u" && echo "$sha  $dest.part" | sha256sum -c --quiet - \
      && mv -f "$dest.part" "$dest" && return 0
  done
  rm -f "$dest.part"; return 1
}
get "$MD/640m.onnx" "$SHA_BIG" "https://huggingface.co/SimonJoz/nudenet/resolve/main/640m.onnx" \
    "https://huggingface.co/Kalashnikov/NudeNet/resolve/main/640m.onnx" \
    "https://github.com/notAI-tech/NudeNet/releases/download/v3.4-weights/640m.onnx" || { say "FAIL model 640m"; exit 1; }
get "$MD/marqo384.onnx" "$SHA_MARQO" "$RAW/$MODEL_COMMIT/marqo384.onnx" || { say "FAIL model marqo"; exit 1; }
if ! { [ -f "$MD/eva448.onnx" ] && echo "$SHA_EVA  $MD/eva448.onnx" | sha256sum -c --quiet - 2>/dev/null; }; then
  rm -f "$MD/eva448.onnx.tmp"
  for i in 0 1 2 3; do
    curl --proto '=https' --tlsv1.2 -fsSL --max-time 900 "$RAW/$MODEL_COMMIT/eva448.onnx.part$i" >> "$MD/eva448.onnx.tmp" || { say "FAIL model eva part$i"; rm -f "$MD/eva448.onnx.tmp"; exit 1; }
  done
  echo "$SHA_EVA  $MD/eva448.onnx.tmp" | sha256sum -c --quiet - || { say "FAIL model eva sha256"; rm -f "$MD/eva448.onnx.tmp"; exit 1; }
  mv -f "$MD/eva448.onnx.tmp" "$MD/eva448.onnx"
fi
if ! { [ -f "$MD/eva448_int8.onnx" ] && echo "$SHA_EVA8  $MD/eva448_int8.onnx" | sha256sum -c --quiet - 2>/dev/null; }; then
  rm -f "$MD/eva448_int8.onnx.tmp"
  for i in 0 1; do
    curl --proto '=https' --tlsv1.2 -fsSL --max-time 900 "$RAW/$MODEL8_COMMIT/eva448_int8.onnx.part$i" >> "$MD/eva448_int8.onnx.tmp" || { say "FAIL model eva8 part$i"; rm -f "$MD/eva448_int8.onnx.tmp"; exit 1; }
  done
  echo "$SHA_EVA8  $MD/eva448_int8.onnx.tmp" | sha256sum -c --quiet - || { say "FAIL model eva8 sha256"; rm -f "$MD/eva448_int8.onnx.tmp"; exit 1; }
  mv -f "$MD/eva448_int8.onnx.tmp" "$MD/eva448_int8.onnx"
fi
chown -R "$OWN" "$MD"; chmod 755 "$MD"; chmod 644 "$MD"/*.onnx
say "models=OK $(du -sh "$MD" | cut -f1)"
if ! command -v tesseract >/dev/null || ! tesseract --list-langs 2>/dev/null | grep -qx fas; then
  DEBIAN_FRONTEND=noninteractive apt-get -qq update >/dev/null 2>&1
  DEBIAN_FRONTEND=noninteractive apt-get -y -qq install tesseract-ocr tesseract-ocr-fas tesseract-ocr-eng >/dev/null 2>&1 || { say "FAIL apt install tesseract"; exit 1; }
fi
say "ocr=$(tesseract --version 2>/dev/null | head -1) langs=$(tesseract --list-langs 2>/dev/null | grep -xE 'fas|eng' | tr '\n' ',')"

# ---- 2. code (wkvision.py + nsfw.py patch) into a staging copy -----------------------------------
TMP=$(mktemp -d); trap 'rm -rf "$TMP"; finish' EXIT
curl --proto '=https' --tlsv1.2 -fsSL --max-time 60 -o "$TMP/wkvision.py" "$RAW/$CODE_COMMIT/guardap/wkvision.py" \
  && echo "$SHA_WKV  $TMP/wkvision.py" | sha256sum -c --quiet - || { say "FAIL wkvision download/sha"; exit 1; }
curl --proto '=https' --tlsv1.2 -fsSL --max-time 60 -o "$TMP/wkocr.py" "$RAW/$CODE_COMMIT/guardap/wkocr.py" \
  && echo "$SHA_OCR  $TMP/wkocr.py" | sha256sum -c --quiet - || { say "FAIL wkocr download/sha"; exit 1; }
curl --proto '=https' --tlsv1.2 -fsSL --max-time 60 -o "$TMP/patch_nsfw.py" "$RAW/$CODE_COMMIT/guardap/patch_nsfw.py" \
  && echo "$SHA_PATCH  $TMP/patch_nsfw.py" | sha256sum -c --quiet - || { say "FAIL patch download/sha"; exit 1; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-ap-$TS"; mkdir -p "$BK"
cp -a "$APP/nsfw.py" "$BK/"; [ -f "$APP/wkvision.py" ] && cp -a "$APP/wkvision.py" "$BK/"; [ -f "$APP/wkocr.py" ] && cp -a "$APP/wkocr.py" "$BK/"
cp -a "$APP/nsfw.py" "$TMP/nsfw.py"
curl --proto '=https' --tlsv1.2 -fsSL --max-time 60 -o "$TMP/patch_nsfw2.py" "$RAW/$CODE_COMMIT/guardap/patch_nsfw2.py" \
  && echo "$SHA_PATCH2  $TMP/patch_nsfw2.py" | sha256sum -c --quiet - || { say "FAIL patch2 download/sha"; rm -rf "$BK"; exit 1; }
P=$(python3 "$TMP/patch_nsfw.py" "$TMP/nsfw.py" 2>&1 | tail -1); say "patch=$P"
grep -q PATCH_OK <<< "$P" || { say "FAIL patch (nothing changed)"; rm -rf "$BK"; exit 1; }
P=$(python3 "$TMP/patch_nsfw2.py" "$TMP/nsfw.py" 2>&1 | tail -1); say "patch2=$P"
grep -q PATCH2_OK <<< "$P" || { say "FAIL patch2 (nothing changed)"; rm -rf "$BK"; exit 1; }

# ---- 3. preflight in the staging folder, with the bot's own venv, as the bot user -----------------
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" 2>/dev/null; cp "$TMP/nsfw.py" "$TMP/wkvision.py" "$TMP/wkocr.py" "$TMP/stage/"
ln -s "$MD" "$TMP/stage/models"; chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "${OWN%%:*}" timeout 300 "$PY" - <<'PYF' 2>&1 | grep -E '^PF' | tail -12
import time, os, tempfile, numpy as np
from PIL import Image
t = time.time()
import nsfw, wkvision
nsfw.load()
print(f"PF ready={wkvision.ready()} load={time.time()-t:.1f}s")
d = tempfile.mkdtemp()
samples = []
rng = np.random.default_rng(7)
for name, arr in (("noise", rng.integers(0, 255, (720, 720, 3), dtype=np.uint8)),
                  ("sky", np.dstack([np.linspace(90, 200, 720 * 720).reshape(720, 720)] * 3).astype(np.uint8)),
                  ("skin", np.full((640, 480, 3), (224, 172, 140), np.uint8))):
    p = os.path.join(d, name + ".jpg"); Image.fromarray(arr).save(p, quality=90); samples.append((name, open(p, "rb").read()))
bad = 0; t = time.time(); n = 0
for name, data in samples:
    for lv in (1, 2, 3):
        sc = nsfw.classify_images([data], "photo", lv); n += 1
        if nsfw.verdict(sc, lv)[0]: bad += 1
print(f"PF clean_images_false_hits={bad} stage1={(time.time()-t)/n*1000:.0f}ms")
im = wkvision._rgb(os.path.join(d, "skin.jpg")); t = time.time()
wkvision._S["eva"].run(None, {"x": wkvision._prep_eva(im)}); t2 = time.time()
wkvision._S["big"].detect(os.path.join(d, "skin.jpg"))
print(f"PF stage2 eva={(t2-t)*1000:.0f}ms big640={(time.time()-t2)*1000:.0f}ms")
import io
fr = []
for i in range(16):
    b = io.BytesIO(); Image.fromarray(np.full((480, 360, 3), (224 - i, 172, 140), np.uint8)).save(b, "JPEG"); fr.append(b.getvalue())
t = time.time(); sc = nsfw.classify_images(fr, "video", 3)
print(f"PF video16_worst_case={time.time()-t:.1f}s hit={nsfw.verdict(sc, 3)[0]} deep={wkvision.STATS['stage2']} fast_int8={wkvision.STATS['fast_int8']} full={wkvision.STATS['full_fp32']}")
x = wkvision._prep_eva(im); t = time.time(); wkvision._S["eva8"].run(None, {"x": x}); print(f"PF eva_int8={(time.time()-t)*1000:.0f}ms")
import cv2
src = (np.random.default_rng(3).integers(0, 255, (48, 64, 3), dtype=np.uint8))
src = cv2.resize(src, (640, 480), interpolation=cv2.INTER_CUBIC)
enc = lambda a, q=90: cv2.imencode(".jpg", a, [cv2.IMWRITE_JPEG_QUALITY, q])[1].tobytes()
wkvision.remember([enc(src)], {"__SEV_HIGH__": .95, "__WHOLE__": .95})
other = cv2.resize(np.random.default_rng(4).integers(0, 255, (48, 64, 3), dtype=np.uint8), (640, 480), interpolation=cv2.INTER_CUBIC)
fp_ok = wkvision.known([enc(cv2.resize(src, (320, 240)), 35)]) and not wkvision.known([enc(other)])
print(f"PF fingerprints={'OK' if fp_ok else 'FAIL'} wrapped={getattr(nsfw.classify_images, '_wk_fp', False)}")
ad = np.full((420, 1100, 3), 255, np.uint8)
cv2.putText(ad, "FREE PORN VIDEOS", (40, 160), cv2.FONT_HERSHEY_SIMPLEX, 2.6, (0, 0, 0), 7)
cv2.putText(ad, "xvideos.com/hot", (40, 320), cv2.FONT_HERSHEY_SIMPLEX, 2.6, (0, 0, 0), 7)
t = time.time(); sc = nsfw.classify_images([enc(ad)], "photo", 2)
import wkocr
print(f"PF ocr={'OK' if nsfw.verdict(sc, 2)[0] else 'FAIL'} {time.time()-t:.1f}s reason={sc.get('__OCR__')}")
ok = wkvision.verdict({"__WHOLE__": .95, "__SEV_HIGH__": .9, "__SEV_MED__": .95}, 2)[0] and not wkvision.verdict(
    {"FEMALE_BREAST_EXPOSED": .8, "__WHOLE__": .1, "__SEV_HIGH__": .01, "__SEV_MED__": .02}, 3)[0]
print(f"PF rules={'OK' if ok else 'FAIL'} revision={nsfw.REVISION}")
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
if ! grep -q "PF ready=True" <<< "$PF" || ! grep -q "PF clean_images_false_hits=0" <<< "$PF" || ! grep -q "PF rules=OK" <<< "$PF" || ! grep -q "PF fingerprints=OK wrapped=True" <<< "$PF" || ! grep -q "PF ocr=OK" <<< "$PF"; then
  say "${R}PREFLIGHT_FAIL — nothing changed, the bot keeps running as before${N}"; rm -rf "$BK"; exit 1
fi

# ---- 4. switch + restart, watch; any problem -> restore and restart the old code -------------------
install -o "${OWN%%:*}" -g "${OWN##*:}" -m 644 "$TMP/wkvision.py" "$APP/wkvision.py"
install -o "${OWN%%:*}" -g "${OWN##*:}" -m 644 "$TMP/wkocr.py" "$APP/wkocr.py"
install -o "${OWN%%:*}" -g "${OWN##*:}" -m 644 "$TMP/nsfw.py" "$APP/nsfw.py"
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
systemctl restart "$SVC"
ok=0
for i in $(seq 1 30); do
  sleep 2
  J=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)
  grep -q "vision models ready" <<< "$J" && ok=1 && break
  systemctl is-active --quiet "$SVC" || break
done
sleep 6
J=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)
TB=$(sed -n '/vision models ready/,$p' <<< "$J" | grep -cE "Traceback|Error.*(wkvision|nsfw)")
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ]; then
  M=$(systemctl show -p MemoryCurrent --value $SVC); [[ $M =~ ^[0-9]+$ ]] && M="$((M / 1048576))MB" || M=n/a
  say "${G}AP_OK — new anti-porn is live${N} rss=$M backup=$BK"
else
  say "${R}START_FAIL -> ROLLBACK${N} (vision_ready=$ok tracebacks=$TB)"
  grep -E "Error|Traceback|vision" <<< "$J" | tail -4 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  cp -a "$BK/nsfw.py" "$APP/nsfw.py"
  if [ -f "$BK/wkvision.py" ]; then cp -a "$BK/wkvision.py" "$APP/wkvision.py"; else rm -f "$APP/wkvision.py"; fi
  if [ -f "$BK/wkocr.py" ]; then cp -a "$BK/wkocr.py" "$APP/wkocr.py"; else rm -f "$APP/wkocr.py"; fi
  systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old code restored; models stay in $MD, unused)"
  exit 1
fi
