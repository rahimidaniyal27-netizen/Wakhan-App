"""WAKHAN Guard — porn-site links. ~1 million adult domains (3 public blocklists, refreshed weekly by
wk-porndomains-update.py) kept as sorted 64-bit hashes (about 8 MB of memory). Looks at every place a link can
hide: text, caption, hidden links (text_link), buttons and the link preview."""
import hashlib
import logging
import os
import re
import threading
import time

import numpy as np

log = logging.getLogger("wakhan.domains")
FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "porndomains.npy")
# big platforms are never blocked as a whole (a single bad profile on them is the image checks' job)
NEVER = {"t.me", "telegram.me", "telegram.org", "telegra.ph", "google.com", "youtube.com", "youtu.be", "instagram.com",
         "facebook.com", "fb.com", "x.com", "twitter.com", "tiktok.com", "reddit.com", "tumblr.com", "wikipedia.org",
         "imgur.com", "discord.com", "discord.gg", "ok.ru", "vk.com", "bit.ly", "t.co", "tinyurl.com", "linktr.ee",
         "aparat.com", "namasha.com", "telewebion.com", "bing.com", "yahoo.com", "archive.org", "medium.com",
         "pinterest.com", "snapchat.com", "twitch.tv", "kick.com", "mega.nz", "dropbox.com", "github.com",
         "wakhan.app", "kabulcafe.uk", "whatsapp.com", "wa.me", "apple.com", "microsoft.com", "amazon.com"}
_HOST = re.compile(r"(?i)(?:https?://)?(?:[a-z0-9-]{1,63}\.)+[a-z]{2,24}(?::\d+)?(?=[/\s?#)\]>'\"]|$)")
_S = {"arr": np.zeros(0, np.uint64), "mtime": 0.0, "checked": 0.0}
_LOCK = threading.Lock()


def h64(domain):
    return np.uint64(int.from_bytes(hashlib.blake2b(domain.encode(), digest_size=8).digest(), "big"))


def _load():
    now = time.time()
    if now - _S["checked"] < 600 and len(_S["arr"]):
        return
    with _LOCK:
        _S["checked"] = now
        try:
            mt = os.path.getmtime(FILE)
            if mt != _S["mtime"]:
                arr = np.load(FILE, allow_pickle=False)
                if arr.dtype == np.uint64 and arr.ndim == 1 and len(arr) > 10000:
                    _S["arr"], _S["mtime"] = arr, mt
                    log.info("porn domains loaded: %d", len(arr))
        except FileNotFoundError:
            pass
        except Exception as exc:  # noqa: BLE001
            log.warning("porn domains not loaded: %s", type(exc).__name__)


def _norm(host):
    host = host.lower().strip().strip(".")
    host = re.sub(r"^[a-z]+://", "", host).split("/")[0].split(":")[0].split("@")[-1]
    if host.startswith("www."):
        host = host[4:]
    try:
        host = host.encode("idna").decode()
    except Exception:  # noqa: BLE001
        pass
    return host


def lookup(host):
    """The listed domain this host belongs to (host itself or a parent), or None."""
    _load()
    arr = _S["arr"]
    host = _norm(host)
    if not arr.size or not host or "." not in host:
        return None
    parts = host.split(".")
    for i in range(0, len(parts) - 1):
        d = ".".join(parts[i:])
        if d in NEVER:
            return None
        k = h64(d)
        j = int(np.searchsorted(arr, k))
        if j < arr.size and arr[j] == k:
            return d
    return None


def _urls(m):
    out = []
    for text, ents in ((getattr(m, "text", None), getattr(m, "entities", None)),
                       (getattr(m, "caption", None), getattr(m, "caption_entities", None))):
        if text:
            out += [x.group(0) for x in _HOST.finditer(text)]
        for e in ents or []:
            if getattr(e, "url", None):
                out.append(e.url)
    rm = getattr(m, "reply_markup", None)
    for row in (getattr(rm, "inline_keyboard", None) or []):
        for b in row:
            if getattr(b, "url", None):
                out.append(b.url)
    lp = getattr(m, "link_preview_options", None)
    if getattr(lp, "url", None):
        out.append(lp.url)
    return out[:50]


def hit(m):
    for u in _urls(m):
        d = lookup(u)
        if d:
            return d
    return None
