"""Signed picture links: /wk/up/<uid>.jpg?s=<signature> opens without login (Telegram fetches card pictures
that way); without a valid signature the old login check stays. Key: data/up.key (owner-only).
Usage: patch_upsig.py APP_DIR -> UPSIG_OK / UPSIG_OK already / UPSIG_FAIL <why>"""
import os, sys
P = os.path.join(sys.argv[1], "web.py")
s = open(P, encoding="utf-8").read()
if "WK_UP_SIGNED" in s:
    print("UPSIG_OK already"); raise SystemExit
A = "async def user_photo(req):\n"
if s.count(A) != 1:
    print("UPSIG_FAIL user_photo found %d times" % s.count(A)); raise SystemExit(1)
NEW = '''_UPKEY = {}


def _up_sig(uid):
    import hmac, hashlib, os as _o
    if "k" not in _UPKEY:
        try:
            _UPKEY["k"] = open(_o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "data", "up.key"), "rb").read().strip()
        except Exception:
            _UPKEY["k"] = b""
    if not _UPKEY["k"]:
        return ""
    return hmac.new(_UPKEY["k"], str(uid).encode(), hashlib.sha256).hexdigest()[:20]


async def user_photo(req):  # WK_UP_SIGNED: card pictures for inline whispers
    sig = req.query.get("s", "")
    if not sig:
        return await _user_photo_auth(req)
    import hmac, os as _o
    try:
        uid = int(req.match_info["uid"])
    except Exception:
        raise web.HTTPNotFound()
    good = _up_sig(uid)
    if not good or not hmac.compare_digest(sig, good):
        raise web.HTTPForbidden()
    hdr = {"Cache-Control": "max-age=3600"}
    f = _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), "data", "zz_up", "%d.jpg" % uid)
    if _o.path.exists(f) and time.time() - _o.path.getmtime(f) < 86400:
        with open(f, "rb") as fh:
            return web.Response(body=fh.read(), content_type="image/jpeg", headers=hdr)
    c = UPHOTO.get(uid)
    if not c or time.time() - c[0] > 21600:
        data = b""
        try:
            import io as _io
            ph = await B.BOT.get_user_profile_photos(uid, limit=1)
            if ph.photos:
                sz = ph.photos[0]
                buf = _io.BytesIO()
                await B.BOT.download(sz[min(1, len(sz) - 1)].file_id, destination=buf)
                data = buf.getvalue()
        except Exception:
            data = b""
        if len(UPHOTO) > 3000:
            UPHOTO.clear()
        c = UPHOTO[uid] = (time.time() if data else time.time() - 21600 + 600, data)
    if not c[1]:
        raise web.HTTPNotFound(headers={"Cache-Control": "no-store"})
    return web.Response(body=c[1], content_type="image/jpeg", headers=hdr)


async def _user_photo_auth(req):
'''
s = s.replace(A, NEW)
compile(s, "web.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
os.replace(P + ".new", P)
print("UPSIG_OK")
