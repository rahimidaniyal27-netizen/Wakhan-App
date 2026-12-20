"""WAKHAN Guard — read the text inside a photo (Tesseract, on this server) to catch porn adverts whose words or
links are part of the picture. Only a photo that passed the visual checks is read; nothing is stored.
A hit needs a porn-site link, an explicit advert phrase, or an explicit word together with an advert sign
(a link, @username, phone number, «join / عضو / کانال …»)."""
import re
import shutil
import subprocess

import numpy as np

LANGS = "fas+eng"
_FA = str.maketrans({"ي": "ی", "ى": "ی", "ئ": "ی", "ك": "ک", "ة": "ه", "ۀ": "ه", "أ": "ا", "إ": "ا", "آ": "ا",
                     **{c: str(i) for i, c in enumerate("۰۱۲۳۴۵۶۷۸۹")}, **{c: str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")}})
_JUNK = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff\u064b-\u065f\u0670]")
STRONG = ["فیلم سوپر", "سوپر ایرانی", "سوپر افغانی", "فیلم سکسی", "کلیپ سکسی", "چت سکسی", "سکس چت", "عکس سکسی",
          "فیلم پورن", "سایت پورن", "کانال سکسی", "گروه سکسی", "گروپ سکسی", "سکس ایرانی", "سکس افغانی", "سکس خارجی",
          "porn video", "porn videos", "free porn", "sex video", "sex videos", "sex chat", "xxx video", "xxx videos",
          "send nudes", "onlyfans"]
WEAK = ["سکس", "سکسی", "پورن", "پورنو", "لخت", "برهنه", "porn", "porno", "sex", "sexy", "nude", "nudes", "xxx", "18+"]
AD = re.compile(r"(t\.me|telegram|https?://|www\.|@[a-z0-9_]{4,}|\d{9,}|عضو|جوین|join|vip|کانال|تماس|واتساپ|whatsapp|لینک|دانلود)")
_RX_STRONG = [re.compile(r"(?<![\w])" + re.escape(p) + r"(?![\w])") for p in STRONG]
_RX_WEAK = [re.compile(r"(?<![\w])" + re.escape(p) + r"(?![\w])") for p in WEAK]
_HOSTS = re.compile(r"(?i)(?:[a-z0-9-]{1,63}\.)+[a-z]{2,24}")
STATS = {"read": 0, "hits": 0, "errors": 0}


def available():
    return shutil.which("tesseract") is not None


def norm(t):
    t = _JUNK.sub("", (t or "").translate(_FA)).lower()
    t = re.sub(r"(?<=\d)[\s-](?=\d)", "", t)          # 0912 345 6789 -> 09123456789
    return " ".join(t.split())


def _ocr(img):
    import cv2
    ok, buf = cv2.imencode(".png", img)
    if not ok:
        return ""
    r = subprocess.run(["nice", "-n", "10", "tesseract", "stdin", "stdout", "-l", LANGS, "--psm", "3"],
                       input=buf.tobytes(), capture_output=True, timeout=20)
    return r.stdout.decode("utf-8", "ignore")


def read(data):
    """Text of an encoded image, read twice at two sizes as clean black-on-white (Tesseract is sensitive to size)."""
    import cv2
    g0 = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_GRAYSCALE)
    if g0 is None or min(g0.shape) < 100:
        return ""
    STATS["read"] += 1
    out = []
    m = max(g0.shape)
    for target in (1500, 1000):
        f = max(0.5, min(2.0, target / m))
        g = cv2.resize(g0, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC if f > 1 else cv2.INTER_AREA) if abs(f - 1) > .05 else g0
        _, th = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        if th.mean() < 127:
            th = 255 - th
        out.append(_ocr(th))
    return "\n".join(out)


def judge(text, domain_lookup=None):
    """-> reason string or None."""
    t = norm(text)
    if not t:
        return None
    if domain_lookup:
        for h in _HOSTS.findall(t):
            d = domain_lookup(h)
            if d:
                return "site:" + d
    for p, rx in zip(STRONG, _RX_STRONG):
        if rx.search(t):
            return "phrase:" + p
    if AD.search(t):
        for p, rx in zip(WEAK, _RX_WEAK):
            if rx.search(t):
                return "advert:" + p
    return None


def scan(data, domain_lookup=None):
    try:
        r = judge(read(data), domain_lookup)
        if r:
            STATS["hits"] += 1
        return r
    except Exception:  # noqa: BLE001
        STATS["errors"] += 1
        return None
