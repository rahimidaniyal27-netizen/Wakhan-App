"""wkhyper — WAKHAN «هایپر ویژن»: local SigLIP2 zero-shot categories on top of the anti-porn pipeline.

What it adds (all on this server, nothing uploaded, nothing stored except a log line and the review card):
  gore (blood, corpses), violence (fights, torture), child_abuse, animal_abuse, drugs (cannabis, heroin, cocaine, meth…
  — never cigarettes / hookah / naswar), weapon, hate (nazi / Daesh / KKK symbols), selfharm, plus the helper «child»
  that turns a nudity verdict into «child_sexual» (ban + alert, text-only cards, never re-sent).

How it plugs in:
  * install(app, panel)  — called by wpanel.install; wraps wkvision.enrich/begin so every frame NudeNet looks at also
    gets the SigLIP2 scores (keys __HV_<cat>__ in the same score dict nsfw.py caches), at most HV_PER_MEDIA frames per media.
  * branch(bot, m, g, med) — the 4th branch of bot.media_pipeline (patch_hyper.py): waits for nsfw.check (shared, cached),
    reads the cached scores, decides per the group's hv_* settings and acts (review card / delete / warn / mute / ban).
  * on_callback(q) — «wp:Y:» buttons on the review cards (log channel): پاک کن / درست است / اشتباه بود.
Settings per group (g["s"]): hv_gore, hv_violence, hv_child, hv_animal, hv_drugs, hv_weapon, hv_hate, hv_selfharm
  each one of off / review / delete / punish (punish = delete + the group's porn_action) (defaults below). The legacy «graphic_violence» switch turns
  gore + violence off when it is 0, so old groups behave as before.
"""
import asyncio, html, json, logging, os, re, threading, time
import numpy as np

HYPER_REV = 1
log = logging.getLogger("wakhan.hyper")
APP = {}
P = None
DIR = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(DIR, "models", "siglip2v.onnx")
TEXT = os.path.join(DIR, "models", "hv_text.npz")
SIZE = 256
SCALE = 100.0
HV_PER_MEDIA = 6                      # SigLIP2 looks at most at this many frames of one media (nsfw scan order spreads them)
CATS = ("gore", "violence", "child_abuse", "animal_abuse", "drugs", "weapon", "hate", "selfharm", "child", "sexual")
ORDER = ("child_abuse", "gore", "violence", "hate", "selfharm", "drugs", "weapon", "animal_abuse")
KEY = {"gore": "hv_gore", "violence": "hv_violence", "child_abuse": "hv_child", "animal_abuse": "hv_animal", "drugs": "hv_drugs",
       "weapon": "hv_weapon", "hate": "hv_hate", "selfharm": "hv_selfharm"}
DEF = {"hv_gore": "delete", "hv_violence": "delete", "hv_child": "punish", "hv_animal": "review", "hv_drugs": "delete",
       "hv_weapon": "review", "hv_hate": "delete", "hv_selfharm": "delete"}
ACTIONS = ("off", "review", "delete", "punish")   # punish = delete + the group's «مجازات» of ضد پورن (porn_action: warn / mute / ban)
T_DELETE = {"gore": .80, "violence": .85, "child_abuse": .85, "animal_abuse": .92, "drugs": .80, "weapon": .85, "hate": .85, "selfharm": .85}
T_REVIEW = {"gore": .50, "violence": .55, "child_abuse": .50, "animal_abuse": .60, "drugs": .50, "weapon": .55, "hate": .60, "selfharm": .60}
TOBACCO_MAX = .30                     # drugs are only deleted automatically when the tobacco side is this quiet
CHILD_MIN = .50                       # «child» helper mass that escalates a nudity verdict to child_sexual
FA = {"gore": "خون و جسد", "violence": "خشونت", "child_abuse": "خشونت علیه کودک", "animal_abuse": "آزار حیوان", "drugs": "مواد مخدر",
      "weapon": "اسلحه", "hate": "نماد نفرت", "selfharm": "خودآزاری", "child_sexual": "محتوای جنسی کودک"}
ICON = {"gore": ("blood", "🩸"), "violence": ("warn", "⚠️"), "child_abuse": ("no", "🚫"), "animal_abuse": ("paw", "🐾"), "drugs": ("no", "💊"),
        "weapon": ("gun", "🔫"), "hate": ("no", "🚫"), "selfharm": ("care", "🩹"), "child_sexual": ("no", "🚫")}
NOTICE = {
    "gore": {"fa": "🩸 {n}: تصویر خشونت‌آمیز پاک شد.", "ps": "🩸 {n}: تاوتریخوالی انځور ړنګ شو.", "en": "🩸 {n}: graphic violence removed."},
    "violence": {"fa": "⚠️ {n}: تصویر خشونت‌آمیز پاک شد.", "ps": "⚠️ {n}: تاوتریخوالی انځور ړنګ شو.", "en": "⚠️ {n}: violent content removed."},
    "child_abuse": {"fa": "🚫 {n}: خشونت علیه کودک — پاک شد.", "ps": "🚫 {n}: د ماشوم پر وړاندې تاوتریخوالی — ړنګ شو.", "en": "🚫 {n}: violence against a child — removed."},
    "animal_abuse": {"fa": "🐾 {n}: آزار حیوان — پاک شد.", "ps": "🐾 {n}: د څاروي ځورول — ړنګ شو.", "en": "🐾 {n}: animal cruelty — removed."},
    "drugs": {"fa": "💊 {n}: تصویر مواد مخدر پاک شد.", "ps": "💊 {n}: د نشه‌يي توکو انځور ړنګ شو.", "en": "💊 {n}: drug content removed."},
    "weapon": {"fa": "🔫 {n}: تصویر اسلحه پاک شد.", "ps": "🔫 {n}: د وسلې انځور ړنګ شو.", "en": "🔫 {n}: weapon content removed."},
    "hate": {"fa": "🚫 {n}: نماد نفرت یا تروریستی پاک شد.", "ps": "🚫 {n}: د کرکې یا ترهګرۍ سمبول ړنګ شو.", "en": "🚫 {n}: hate symbol removed."},
    "selfharm": None,                                                   # quietly
    "child_sexual": {"fa": "🚫 پیام پاک شد و فرستنده بن شد.", "ps": "🚫 پیغام ړنګ او لېږونکی بن شو.", "en": "🚫 Message removed; sender banned."},
}
_S = {"sess": None, "txt": None, "ready": None}
_LOCK = threading.Lock()
_RUN = threading.Lock()
_TL = threading.local()
STATS = {"frames": 0, "skipped_budget": 0, "errors": 0, "media": 0, "acted": 0, "review": 0}
RECENT = {}          # (cid, uid) -> ts of the last hyper card (wlog skips the duplicate line)


# ---------------- model ----------------
def ready():
    if _S["ready"] is not None:
        return _S["ready"]
    with _LOCK:
        if _S["ready"] is not None:
            return _S["ready"]
        try:
            import onnxruntime as ort
            if not (os.path.isfile(MODEL) and os.path.isfile(TEXT)):
                raise FileNotFoundError("siglip2v.onnx / hv_text.npz")
            z = np.load(TEXT)
            names, vecs, kind = [str(x) for x in z["names"]], z["vecs"].astype(np.float32), [str(x) for x in z["kind"]]
            pos = {c: np.array([i for i, k in enumerate(kind) if k == "pos:" + c], np.int64) for c in CATS}
            tob = np.array([i for i, k in enumerate(kind) if k == "neg:tobacco"], np.int64)
            _S["txt"] = (names, vecs, pos, tob)
            o = ort.SessionOptions(); o.intra_op_num_threads = max(1, min(4, os.cpu_count() or 1)); o.inter_op_num_threads = 1
            o.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            _S["sess"] = ort.InferenceSession(MODEL, o, providers=["CPUExecutionProvider"])
            _S["sess"].run(["pooler_output"], {"pixel_values": np.zeros((1, 3, SIZE, SIZE), np.float32)})
            _S["ready"] = True
            log.info("hyper vision ready (siglip2 base/16-256, %d prompts, rev %d)", len(names), HYPER_REV)
        except Exception as exc:  # noqa: BLE001
            _S["ready"] = False
            log.warning("hyper vision unavailable: %s %s", type(exc).__name__, str(exc)[:80])
    return _S["ready"]


def _prep(path):
    from PIL import Image
    im = Image.open(path)
    if im.mode in ("RGBA", "LA", "P"):
        rgba = im.convert("RGBA"); bg = Image.new("RGBA", rgba.size, "white"); bg.alpha_composite(rgba); im = bg
    im = im.convert("RGB").resize((SIZE, SIZE), Image.BILINEAR)
    a = (np.asarray(im, np.float32) / 255.0 - 0.5) / 0.5
    return a.transpose(2, 0, 1)[None]


def analyse(path):
    """-> {"gore": mass, ..., "tobacco": mass, "top": best prompt} for one image file (never raises to the caller)"""
    names, vecs, pos, tob = _S["txt"]
    x = _prep(path)
    with _RUN:
        e = _S["sess"].run(["pooler_output"], {"pixel_values": x})[0][0].astype(np.float32)
    e /= (np.linalg.norm(e) + 1e-8)
    sim = vecs @ e
    z = SCALE * sim; z -= z.max(); p = np.exp(z); p /= p.sum()
    out = {c: float(p[pos[c]].sum()) for c in CATS}
    out["tobacco"] = float(p[tob].sum())
    out["topi"] = float(int(np.argmax(sim)))        # index into the prompt list (numbers only: nsfw.aggregate() takes max over every key)
    return out


def prompt_name(i):
    try:
        return _S["txt"][0][int(i)]
    except Exception:
        return ""


def begin():
    _TL.left = HV_PER_MEDIA


def enrich(path, out):
    """adds __HV_<cat>__ keys to one frame's score dict (budgeted per media)"""
    if not ready():
        return out
    left = getattr(_TL, "left", HV_PER_MEDIA)
    if left <= 0:
        STATS["skipped_budget"] += 1
        return out
    _TL.left = left - 1
    try:
        hv = analyse(path)
        out = dict(out)
        for k, v in hv.items():
            out["__HV_%s__" % k] = float(v)
        STATS["frames"] += 1
    except Exception as exc:  # noqa: BLE001
        STATS["errors"] += 1
        log.warning("hyper frame failed: %s", type(exc).__name__)
    return out


def _wrap_vision():
    """put hyper behind wkvision.enrich / begin (nsfw._score calls wkvision.enrich for every frame)"""
    import wkvision
    if getattr(wkvision.enrich, "_wk_hyper", False):
        return
    orig_enrich, orig_begin = wkvision.enrich, wkvision.begin

    def enrich_(path, small):
        return enrich(path, orig_enrich(path, small))

    def begin_():
        begin()
        return orig_begin()
    enrich_._wk_hyper = True; begin_._wk_hyper = True
    wkvision.enrich, wkvision.begin = enrich_, begin_


# ---------------- decision ----------------
def setting(s, cat):
    v = str((s or {}).get(KEY[cat], DEF[KEY[cat]]) or DEF[KEY[cat]])
    if v not in ACTIONS:
        v = DEF[KEY[cat]]
    if cat in ("gore", "violence") and not int((s or {}).get("graphic_violence", 1) or 0):
        v = "off"
    return v


def enabled(s):
    return int((s or {}).get("hyper", 1) or 0) == 1 and any(setting(s, c) != "off" for c in ORDER)


def _frames(scores):
    fr = scores.get("__frames__")
    fr = [f for f in (fr or [scores]) if isinstance(f, dict) and any(k.startswith("__HV_") for k in f)]
    return fr


def _agg(frames, cat):
    """(review score = max over frames, delete score = 2nd best when 2+ frames were scored)"""
    v = sorted((float(f.get("__HV_%s__" % cat, 0.0)) for f in frames), reverse=True)
    if not v:
        return 0.0, 0.0
    return v[0], (v[1] if len(v) >= 2 else v[0])


def verdict(scores, s, porn_hit=False):
    """-> None or {"cat","action","score","top","child"}; action is the group's setting or 'review' for the grey zone"""
    frames = _frames(scores)
    if not frames:
        return None
    child = max(float(f.get("__HV_child__", 0.0)) for f in frames)
    top = prompt_name(max(frames, key=lambda f: max(float(f.get("__HV_%s__" % c, 0.0)) for c in ORDER)).get("__HV_topi__", -1))
    if porn_hit and child >= CHILD_MIN and setting(s, "child_abuse") != "off":
        return {"cat": "child_sexual", "action": "ban", "score": child, "top": top, "child": child}
    best_review = None
    for cat in ORDER:
        act = setting(s, cat)
        if act == "off":
            continue
        hi, sure = _agg(frames, cat)
        if sure >= T_DELETE[cat]:
            if cat == "drugs" and max(float(f.get("__HV_tobacco__", 0.0)) for f in frames) >= TOBACCO_MAX:
                act = "review"
            if cat == "child_abuse" and child < .20:
                act = "review"
            return {"cat": cat, "action": act, "score": sure, "top": top, "child": child}
        if hi >= T_REVIEW[cat] and best_review is None:
            best_review = {"cat": cat, "action": "review", "score": hi, "top": top, "child": child}
    return best_review


def child_risk(m):
    """True when the cached scores of this message's media say «child present» (cards must stay text-only)"""
    try:
        import nsfw
        med = APP["media_of"](m)
        if not med:
            return False
        item = nsfw.CACHE.get((med[1], med[2], nsfw.REVISION))
        if not item:
            return False
        return any(float(f.get("__HV_child__", 0.0)) >= CHILD_MIN for f in _frames(item[1]))
    except Exception:
        return False


# ---------------- the pipeline branch ----------------
async def branch(bot, m, g, med):
    """4th branch of media_pipeline. Returns True when it removed the message."""
    try:
        import nsfw, wexceptions as E
        fresh = APP["group"](m.chat.id)
        s = fresh["s"]
        if not enabled(s) or not APP["active"](fresh) or not ready():
            return False
        if not E.current(m) or getattr(m, "from_user", None) is None:
            return False
        key = (med[1], med[2], nsfw.REVISION)
        try:
            porn_hit, _hits = await nsfw.check(bot, med[0], med[1], med[2], s.get("porn_level", 2))
        except Exception as exc:  # noqa: BLE001
            log.info("hyper: media unreadable (%s)", type(exc).__name__)
            return False
        item = nsfw.CACHE.get(key)
        if not item:
            return False
        STATS["media"] += 1
        v = verdict(item[1], s, porn_hit=bool(porn_hit) and APP["porn_on"](fresh))
        try:
            import wmedia_review as review
            review.trace(m, fresh, "hyper_result", cat=(v or {}).get("cat", "none"), score=round((v or {}).get("score", 0), 2))
        except Exception:
            pass
        if not v:
            return False
        return await act(bot, m, fresh, med, v)
    except asyncio.CancelledError:
        raise
    except Exception as exc:  # noqa: BLE001
        log.warning("hyper branch: %s", type(exc).__name__)
        return False


async def act(bot, m, g, med, v):
    import wexceptions as E
    cat, action = v["cat"], v["action"]
    s = g["s"]
    key = (m.chat.id, m.message_id, E.signature(m))
    if action == "review":
        if key in E.REMOVED:
            return False
        STATS["review"] += 1
        await card(bot, m, g, med, v, status="gray")
        return False
    fresh = await E.may_enforce(bot, m, g, E.media_keys(m), require_porn=False)
    if not fresh:
        return False
    if key in E.REMOVED:
        return True                                   # the porn branch was first; nothing more to do
    try:
        deleted = await bot.delete_message(m.chat.id, m.message_id)
    except Exception as exc:  # noqa: BLE001
        APP["logit"](fresh["id"], m.from_user.id, "media:delete_failed", type(exc).__name__)
        return False
    if deleted is not True:
        return False
    E.REMOVED[key] = time.monotonic()
    while len(E.REMOVED) > 5000:
        E.REMOVED.popitem(last=False)
    STATS["acted"] += 1
    penalty = ""
    real = action
    if action == "punish":
        real = str(s.get("porn_action") or "delete")
    if cat == "child_sexual":
        real = "ban"
    if real in ("warn", "mute", "ban"):
        try:
            penalty = await APP["punish"](bot, fresh, m.from_user, real, mute_hours=s.get("porn_mute_hours", 24)) or ""
        except Exception as exc:  # noqa: BLE001
            log.warning("hyper punish: %s", type(exc).__name__)
    v = dict(v, action=real)
    APP["logit"](fresh["id"], m.from_user.id, "hv:" + cat, "%s:%.2f:%s" % (real, v["score"], v.get("top", "")[:40]))
    txt = NOTICE.get(cat)
    if txt:
        msg = txt.get(fresh.get("lang") or "fa", txt["fa"]).format(n=APP["name_of"](m.from_user))
        try:
            await APP["notice"](bot, fresh["id"], msg + ("\n" + penalty if penalty else ""), 30)
        except Exception:
            pass
    asyncio.get_running_loop().create_task(card(bot, m, fresh, med, v, status="open"))
    if cat == "child_sexual":
        asyncio.get_running_loop().create_task(alert_staff(bot, m, fresh, v))
    return True


# ---------------- cards (log channel) ----------------
def _h(x):
    return html.escape(str(x), quote=False)


def _tables():
    with APP["db"]() as c:
        c.execute("create table if not exists wk_review(id integer primary key autoincrement, chat_id integer, user_id integer, name text, keys text, "
                  "uniq text, action text, ts integer, status text default 'open', actor text default '', log_chat integer, log_mid integer)")


def _label(c, cid, keys, label, actor_id, now):
    for kind, asset in keys:
        try:
            c.execute("insert into wakhan_moderation_labels values(?,?,?,?,?) on conflict(scope,k) do update set label=excluded.label,actor=excluded.actor,ts=excluded.ts",
                      (cid, kind + ":" + asset, label, actor_id, now))
        except Exception as e:
            P._log("hyper label: %s" % e)


def _clean(c, cid, keys, actor_id, now):
    for kind, asset in keys:
        try:
            c.execute("insert into wakhan_clean_media values(?,?,?,?,?) on conflict(scope,kind,asset) do update set actor=excluded.actor,ts=excluded.ts",
                      (cid, kind, asset, actor_id, now))
            c.execute("delete from wakhan_moderation_labels where scope=? and k=?", (cid, kind + ":" + asset))
        except Exception as e:
            P._log("hyper clean: %s" % e)


def _row(rid):
    with APP["db"]() as c:
        c.row_factory = __import__("sqlite3").Row
        r = c.execute("select * from wk_review where id=?", (rid,)).fetchone()
    return dict(r) if r else None


def _link(cid, mid):
    sc = str(cid)
    return "https://t.me/c/%s/%d" % (sc[4:] if sc.startswith("-100") else sc.lstrip("-"), mid)


def _cat_of(d):
    parts = (d.get("action") or "").split(":")
    return parts[1] if len(parts) > 1 and parts[0] == "hv" else ""


def caption(d, title):
    E = P.E
    cat = _cat_of(d)
    ic = ICON.get(cat, ("shield", "🛡"))
    act = (d.get("action") or "").split(":")[-1]
    act_fa = {"review": "بررسی لازم", "delete": "فقط پاک شد", "warn": "پاک + اخطار", "mute": "پاک + سکوت", "ban": "پاک + بن", "punish": "پاک + مجازات"}.get(act, act)
    head = "هایپر ویژن: %s" % FA.get(cat, cat)
    if d["status"] == "gray":
        head += " · مشکوک"
    elif d["status"] == "open":
        head += " · پاک شد"
    else:
        head += " · بازبینی شد"
    lines = ["%s <b>%s</b> · %s" % (E(*ic), head, _h(title)),
             "%s <a href=\"tg://user?id=%d\">%s</a> <code>%d</code>" % (E("id", "🪪"), d["user_id"], _h(d["name"]), d["user_id"]),
             "%s کار ربات: <b>%s</b>" % (E("mute", "⚖️"), act_fa)]
    try:
        extra = json.loads(d.get("keys") or "{}")
        if isinstance(extra, dict) and extra.get("score") is not None:
            lines.append("%s اطمینان: <b>%d%%</b>" % (E("stats", "📊"), int(float(extra["score"]) * 100)))
        if isinstance(extra, dict) and extra.get("mid"):
            lines.append("%s <a href=\"%s\">دیدن پیام</a>" % (E("link", "🔗"), _link(d["chat_id"], int(extra["mid"]))))
    except Exception:
        pass
    if d["status"] == "ok":
        lines += ["", "✅ <b>درست بود</b> · توسط %s" % _h(d["actor"])]
    elif d["status"] == "no":
        lines += ["", "❌ <b>اشتباه بود</b> · توسط %s" % _h(d["actor"]), "✅ کار ربات برگشت و این رسانه در این گروپ دیگر پاک نمی‌شود"]
    elif d["status"] == "del":
        lines += ["", "🗑 <b>پاک شد</b> · توسط %s" % _h(d["actor"])]
    elif d["status"] == "gray":
        lines += ["", "ربات مطمئن نبود؛ یکی از مدیران تصمیم بگیرد."]
    return "\n".join(lines)


def kb(d):
    if d["status"] == "gray":
        return P.KB([[P.B("پاک کن", "wp:Y:del:%d" % d["id"], "danger", "trash"), P.B("درست است", "wp:Y:ok:%d" % d["id"], "success", "ok")]])
    if d["status"] == "open":
        return P.KB([[P.B("درست بود", "wp:Y:ok:%d" % d["id"], "success", "ok"), P.B("اشتباه بود", "wp:Y:no:%d" % d["id"], "danger", "no")]])
    return {"inline_keyboard": []}


def _pick(m):
    if getattr(m, "photo", None):
        return "sendPhoto", "photo", m.photo[-1].file_id
    for attr, method in (("video", "sendVideo"), ("animation", "sendAnimation")):
        v = getattr(m, attr, None)
        if v:
            return method, attr, v.file_id
    for attr in ("sticker", "video_note", "document"):
        v = getattr(m, attr, None)
        th = getattr(v, "thumbnail", None) if v else None
        if th:
            return "sendPhoto", "photo", th.file_id
    return None


async def card(bot, m, g, med, v, status):
    """log-channel card; media is re-sent (spoiler) only for non-child categories. Without a log channel the group's
    owner gets a private text alert for grey-zone items."""
    try:
        s = g["s"]
        ch = s.get("log_chat")
        u = m.from_user
        name = re.sub(r"[<>&]", "", u.first_name or "")[:28] or str(u.id)
        cat = v["cat"]
        extra = {"score": round(float(v["score"]), 3), "mid": m.message_id, "top": (v.get("top") or "")[:60], "keys": [list(k) for k in __import__("wexceptions").media_keys(m)]}
        with APP["db"]() as c:
            rid = c.execute("insert into wk_review(chat_id, user_id, name, keys, uniq, action, ts, status, log_chat) values(?,?,?,?,?,?,?,?,?)",
                            (g["id"], u.id, name, json.dumps(extra), med[1] if med else "", "hv:%s:%s" % (cat, v["action"]), int(time.time()), status, ch or 0)).lastrowid
        RECENT[(g["id"], u.id)] = time.time()
        d = _row(rid)
        title = re.sub(r"[<>&]", "", getattr(m.chat, "title", "") or "")[:40]
        cap, mk = caption(d, title), kb(d)
        if not ch:
            if status == "gray":
                try:
                    import wbetray
                    await wbetray.alert(bot, g["id"], P._plain_text(cap), mk, mention_group=False, title="هایپر ویژن", icon=ICON.get(cat, ("shield", "🛡")))
                except Exception as e:
                    P._log("hyper alert: %s" % e)
            return
        import wlog
        if not wlog.cats(s).get("prot"):
            return
        text_only = cat in ("child_sexual", "child_abuse") or (v.get("child", 0) >= CHILD_MIN)
        pick = None if text_only else _pick(m)
        ok, res = False, None
        if pick:
            method, field, fid = pick
            ok, res = await P.api(bot, method, chat_id=ch, **{field: fid}, caption=cap, parse_mode="HTML", has_spoiler=True, reply_markup=mk, disable_notification=True)
            if not ok and P._emoji_err(res):
                ok, res = await P.api(bot, method, chat_id=ch, **{field: fid}, caption=P._plain_text(cap), parse_mode="HTML", has_spoiler=True,
                                      reply_markup=P._plain_kb(mk), disable_notification=True)
        sent_text = False
        if not ok:
            ok, res = await P.api(bot, "sendMessage", chat_id=ch, text=P._plain_text(cap), parse_mode="HTML", reply_markup=P._plain_kb(mk),
                                  disable_notification=True, disable_web_page_preview=True)
            sent_text = True
        if ok and isinstance(res, dict) and res.get("message_id"):
            with APP["db"]() as c:
                c.execute("update wk_review set log_mid=? where id=?", (res["message_id"] * (-1 if sent_text else 1), rid))
    except Exception as e:
        P._log("hyper card: %s" % e)


async def alert_staff(bot, m, g, v):
    """child_sexual: text-only alert to the group's owner (wbetray also copies the bot's maker); never the media."""
    try:
        txt = ("🚫 <b>هایپر ویژن — هشدار جدی</b>\nدر گروپ <b>%s</b> رسانه‌ای با نشانهٔ محتوای جنسی کودک پاک و فرستنده بن شد.\n"
               "فرستنده: <a href=\"tg://user?id=%d\">%s</a> <code>%d</code>\nرسانه جایی ذخیره یا فرستاده نشده. اگر مطمئن شدید، به تلگرام گزارش دهید: stopCA@telegram.org"
               % (_h(getattr(m.chat, "title", "") or g["id"]), m.from_user.id, _h(m.from_user.first_name or ""), m.from_user.id))
        import wbetray
        await wbetray.alert(bot, g["id"], txt, None, mention_group=False, title="هایپر ویژن", icon=("no", "🚫"))
    except Exception as e:
        P._log("hyper staff alert: %s" % e)


async def _redraw(bot, d):
    title = ""
    try:
        title = re.sub(r"[<>&]", "", (await bot.get_chat(d["chat_id"])).title or "")[:40]
    except Exception:
        pass
    cap, mk = P._plain_text(caption(d, title)), kb(d)
    mid = d.get("log_mid") or 0
    if not d.get("log_chat") or not mid:
        return
    if mid < 0:
        await P.api(bot, "editMessageText", chat_id=d["log_chat"], message_id=-mid, text=cap, parse_mode="HTML", reply_markup=mk, disable_web_page_preview=True)
    else:
        await P.api(bot, "editMessageCaption", chat_id=d["log_chat"], message_id=mid, caption=cap, parse_mode="HTML", reply_markup=mk)


async def decide(bot, rid, act, actor_user):
    """shared by the card buttons and the mini app queue. act: ok / no / del. -> (ok, message)"""
    d = _row(rid)
    if not d or not (d.get("action") or "").startswith("hv:"):
        return False, "پیدا نشد."
    if d["status"] not in ("open", "gray"):
        return False, "قبلاً بازبینی شده."
    cid = d["chat_id"]
    cat = _cat_of(d)
    try:
        extra = json.loads(d.get("keys") or "{}")
    except Exception:
        extra = {}
    keys = [tuple(k) for k in (extra.get("keys") or [])] if isinstance(extra, dict) else []
    actor = re.sub(r"[<>&]", "", getattr(actor_user, "first_name", "") or "")[:28] or str(getattr(actor_user, "id", 0))
    now = int(time.time())
    if d["status"] == "gray" and act == "no":
        act = "ok"                                       # grey card: «درست است» = clean
    if d["status"] == "gray" and act == "ok":
        new = "ok"
        with APP["db"]() as c:
            _clean(c, cid, keys, actor_user.id, now)
            c.execute("update wk_review set status=?, actor=? where id=?", ("ok", actor, d["id"]))
        APP["logit"](cid, actor_user.id, "hvreview:clean", "%s:%d" % (cat, d["user_id"]))
    elif d["status"] == "gray" and act == "del":
        mid = int(extra.get("mid") or 0) if isinstance(extra, dict) else 0
        done = False
        if mid:
            try:
                done = await bot.delete_message(cid, mid) is True
            except Exception as e:
                P._log("hyper del: %s" % e)
        with APP["db"]() as c:
            _label(c, cid, keys, "violence" if cat in ("gore", "violence", "child_abuse", "animal_abuse") else "sexual" if cat == "child_sexual" else cat, actor_user.id, now)
            c.execute("update wk_review set status=?, actor=? where id=?", ("del", actor, d["id"]))
        APP["logit"](cid, actor_user.id, "hv:" + cat, "manual:%s" % ("deleted" if done else "already_gone"))
        new = "del"
    elif d["status"] == "open" and act == "ok":
        with APP["db"]() as c:
            _label(c, cid, keys, "violence" if cat in ("gore", "violence", "child_abuse", "animal_abuse") else "sexual" if cat == "child_sexual" else cat, actor_user.id, now)
            c.execute("update wk_review set status=?, actor=? where id=?", ("ok", actor, d["id"]))
        APP["logit"](cid, actor_user.id, "hvreview:ok", "%s:%d" % (cat, d["user_id"]))
        new = "ok"
    elif d["status"] == "open" and act == "no":
        with APP["db"]() as c:
            _clean(c, cid, keys, actor_user.id, now)
            c.execute("update wk_review set status=?, actor=? where id=?", ("no", actor, d["id"]))
        a = (d.get("action") or "").split(":")[-1]
        try:
            if a == "ban":
                await bot.unban_chat_member(cid, d["user_id"], only_if_banned=True)
            elif a == "mute":
                await APP["unrestrict"](bot, cid, d["user_id"])
        except Exception as e:
            P._log("hyper undo: %s" % e)
        try:
            await APP["notice"](bot, cid, "%s پیام <b>%s</b> اشتباهی پاک شده بود؛ %s" % (
                P.E("ok", "✅"), _h(d["name"]), "بنش برداشته شد." if a == "ban" else "سکوتش برداشته شد." if a == "mute" else "ببخشید."), 30)
        except Exception:
            pass
        APP["logit"](cid, actor_user.id, "hvreview:no", "%s:%d" % (cat, d["user_id"]))
        new = "no"
    else:
        return False, "این دکمه برای این کارت نیست."
    d.update(status=new, actor=actor)
    try:
        await _redraw(bot, d)
    except Exception:
        pass
    return True, "ثبت شد"


async def on_callback(q):
    bot, u = q.bot, q.from_user
    parts = (q.data or "").split(":")
    act = parts[2] if len(parts) > 2 else ""
    rid = int(parts[3]) if len(parts) > 3 and parts[3].isdigit() else 0
    d = _row(rid) if rid else None
    if not d or act not in ("ok", "no", "del"):
        return await q.answer("پیدا نشد.")
    rights, role = await P.rights_of(bot, d["chat_id"], u.id)
    if role is None or not ({"ban", "mute", "settings", "purge"} & set(rights or [])) and role not in ("developer", "owner", "assistant"):
        return await q.answer("فقط مدیرانی که حق پاک‌کردن، بن یا تنظیمات دارند.", show_alert=True)
    ok, msg = await decide(bot, rid, act, u)
    await q.answer(msg, show_alert=not ok)


def pending(cid, limit=30):
    """grey-zone items for the mini app queue"""
    out = []
    try:
        with APP["db"]() as c:
            c.row_factory = __import__("sqlite3").Row
            rows = c.execute("select id, user_id, name, keys, action, ts from wk_review where chat_id=? and status='gray' and action like 'hv:%' order by id desc limit ?",
                             (cid, limit)).fetchall()
        for r in rows:
            try:
                extra = json.loads(r["keys"] or "{}")
            except Exception:
                extra = {}
            cat = (r["action"] or "").split(":")[1] if ":" in (r["action"] or "") else ""
            out.append({"id": r["id"], "uid": r["user_id"], "name": r["name"], "cat": cat, "cat_fa": FA.get(cat, cat), "score": int(float(extra.get("score", 0)) * 100),
                        "ts": int(r["ts"]), "link": _link(cid, int(extra.get("mid") or 0)) if extra.get("mid") else "", "top": extra.get("top", "")})
    except Exception as e:
        P._log("hyper pending: %s" % e)
    return out


def status():
    return {"rev": HYPER_REV, "ready": _S["ready"], **STATS}


NEEDED = ("db", "group", "active", "porn_on", "logit", "punish", "notice", "name_of", "media_of", "unrestrict", "OWNER")


def _fill_app():
    """keys the bot did not put into its app dict are taken from the running bot module (bot.py runs as __main__)"""
    import sys
    main = sys.modules.get("__main__")
    for k in NEEDED:
        if k not in APP and main is not None and hasattr(main, k):
            APP[k] = getattr(main, k)
    if "name_of" not in APP:
        APP["name_of"] = lambda u: (getattr(u, "first_name", "") or str(getattr(u, "id", "")))[:40]
    if "media_of" not in APP:
        def media_of(m):
            if getattr(m, "photo", None):
                p = m.photo[-1]; return p.file_id, p.file_unique_id, "photo"
            for attr, kind in (("animation", "gif"), ("video", "video"), ("video_note", "video"), ("document", "pdf")):
                v = getattr(m, attr, None)
                if v:
                    return v.file_id, v.file_unique_id, kind
            st = getattr(m, "sticker", None)
            if st:
                return st.file_id, st.file_unique_id, "tgs" if st.is_animated else ("webm" if st.is_video else "photo")
            return None
        APP["media_of"] = media_of
    missing = [k for k in NEEDED if k not in APP]
    if missing:
        log.warning("hyper: missing app keys: %s", ",".join(missing))
    return missing


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    _fill_app()
    try:
        _tables()
    except Exception as e:
        panel._log("hyper tables: %s" % e)
    try:
        _wrap_vision()
    except Exception as e:
        panel._log("hyper wrap: %s" % e)
    threading.Thread(target=ready, name="hyper-warm", daemon=True).start()
