"""Hyper Vision rev 7: the whole decision (verdict -> confirm) on the measured pictures (only their saved numbers), the steps, and the media that were left out.
python3 tests_hyper7.py [folder with cv_all.npz]"""
import asyncio, collections, json, os, sqlite3, sys, time, types
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, wkhyper as H
NS = types.SimpleNamespace; bad = []; cnt = [0]
def ok(n, c):
    cnt[0] += 1
    if not c: bad.append("FAULT " + n)
def bank(p):
    z = np.load(p); k = [str(x) for x in z["kind"]]; return [str(x) for x in z["names"]], z["vecs"].astype(np.float32), {c: np.array([i for i, q in enumerate(k) if q == "pos:" + c]) for c in H.CATS}, np.array([i for i, q in enumerate(k) if q == "neg:tobacco"])
B, S = bank(H.TEXT), bank(H.TEXT_SO); H._S.update(txt=B, txt_so=S, ready=True, so_ready=True)
nsfw = types.ModuleType("nsfw"); nsfw.REVISION = "x"; nsfw.CACHE = {}; nsfw.scan_order = lambda n: range(n)
async def read_images(bot, *a): return IM[0]
async def check(bot, *a): return False, []
nsfw.read_images, nsfw.check = read_images, check; sys.modules["nsfw"] = nsfw; IM = [[]]; GEM = [None]; ASK = []
H.analyse_so = lambda data, box=None: dict(data)
async def gem(bot, med, sc, cat): ASK.append(cat); return GEM[0], .95, "x"
async def se(bot, med, sc, cat): return None, 0, "off"
H.gemini_vote, H.sightengine_vote = gem, se
def frame(b, crops=()):
    d = {"__HV_%s__" % k: v for k, v in b.items()}
    for c in H.ORDER: d["__HV_t_%s__" % c] = max([x[c] for x in crops] or [0])
    return d
DB = sqlite3.connect(":memory:")
class Ctx:
    def __enter__(s): return DB
    def __exit__(s, *a): DB.commit(); return False
H.APP.update(db=lambda: Ctx(), group=lambda c: G, active=lambda g: True, porn_on=lambda g: True, media_of=lambda m: None); H._tables(); G = {"id": -5, "s": {}}
E = types.ModuleType("wexceptions"); E.current = lambda m: True; sys.modules["wexceptions"] = E; sys.modules["wmedia_review"] = NS(trace=lambda *a, **k: None); W = types.ModuleType("wteach")
async def no(*a): return False
W.check = no; sys.modules["wteach"] = W; OUT = []
async def act(bot, m, g, med, v): OUT.append(v); return v["action"] != "review"
H.act = act; M = NS(chat=NS(id=-5), from_user=NS(id=9), caption=None, text=None)
async def see(frames, sos, s=None, gemini=None):
    G["s"] = s or {}; OUT.clear(); ASK.clear(); GEM[0] = gemini; IM[0] = sos; nsfw.CACHE[("u", "photo", "x")] = (0, frames[0] if len(frames) == 1 else {"__frames__": frames}); await H.branch(None, M, G, ("f", "u", "photo"))
    v = OUT[-1] if OUT else None; return ("none" if v is None else "card" if v["action"] == "review" else "removed"), (v or {}).get("cat"), v
Z = {c: 0.0 for c in H.CATS + ("tobacco", "topi")}; F = lambda **k: dict(Z, **k)
async def main():
    # ---- single rules
    r = await see([frame(F(weapon=.45, violence=.4))], [F(weapon=.5, violence=.45)]); ok("a threat with a gun, split over two parts: removed %s" % (r,), r[0] == "removed" and r[1] in ("weapon", "violence") and not ASK)
    r = await see([frame(F(violence=.7))], [F(violence=.95)]); ok("no weapon, one model unsure: Gemini is asked, silent -> card %s" % (r,), r[0] == "card" and ASK == ["violence"])
    r = await see([frame(F(violence=.7))], [F(violence=.95)], gemini=True); ok("Gemini agrees: removed", r[0] == "removed"); r = await see([frame(F(violence=.7))], [F(violence=.95)], gemini=False); ok("Gemini says no: card", r[0] == "card")
    r = await see([frame(F(gore=.3))], [F(gore=.02)]); ok("weak hint, big model sees nothing: silence", r[0] == "none"); r = await see([frame(F(gore=.1))], [F(gore=.99)]); ok("no hint: the big model is not asked", r[0] == "none")
    r = await see([frame(F(drugs=.3))], [F(weapon=.97)], gemini=True); ok("the big model names another part %s" % (r,), r[:2] == ("removed", "weapon"))
    r = await see([frame(F(drugs=.6, tobacco=.35))], [F(drugs=.9, tobacco=.4)], gemini=True); ok("a cigarette is never removed %s" % (r,), r[0] != "removed"); r = await see([frame(F(drugs=.9, tobacco=.35))], [F(drugs=.9)], gemini=True); ok("tobacco in the first model alone is enough %s" % (r,), r[0] != "removed")
    r = await see([frame(F(weapon=.95))], [F(weapon=.95)], {"hv_weapon": "review"}); ok("the group wants to look itself", r[0] == "card"); r = await see([frame(F(weapon=.45, violence=.4))], [F(weapon=.5, violence=.45)], {"hv_weapon": "off", "hv_violence": "off"}); ok("both off %s" % (r,), r[0] != "removed")
    r = await see([frame(F(weapon=.95))], [F(weapon=.95)], {"hyper": 0}); ok("all off", r[0] == "none"); r = await see([frame(F(weapon=.9)), frame(F())], [F(weapon=.95), F()]); ok("a film: one frame alone never removes without Gemini %s" % (r,), r[0] == "card")
    r = await see([frame(F(child_abuse=.6, child=.05))], [F(child_abuse=.95, child=.02)], gemini=True); ok("no child in it: violence %s" % (r,), r[:2] == ("removed", "violence")); r = await see([frame(F(child_abuse=.95, child=.6))], [F(child_abuse=.95, child=.6)]); ok("child abuse", r[:2] == ("removed", "child_abuse"))
    H._S["so_ready"] = False; H.ready_so = lambda: H._S["so_ready"]; r = await see([frame(F(weapon=.95))], [F(weapon=.95)]); ok("big model missing: nothing is removed alone", r[0] == "card"); H._S["so_ready"] = True
    # ---- steps
    now = int(time.time()); add = lambda ago, a="hv:gore:delete", st="open", u=9: DB.execute("insert into wk_review(chat_id,user_id,action,ts,status) values(-5,?,?,?,?)", (u, a, now - ago, st))
    ok("first time", H.step(-5, 9, "delete") == "delete"); add(7200); ok("second: silence", H.step(-5, 9, "delete") == "mute"); add(100); add(90); ok("the same album: nothing more", H.step(-5, 9, "delete") == "delete"); DB.execute("delete from wk_review"); add(7200); add(7190); add(7100); ok("an album counts once", H.step(-5, 9, "delete") == "mute"); add(4000, "hv:violence:mute"); ok("third: out", H.step(-5, 9, "delete") == "ban")
    DB.execute("update wk_review set status='no'"); ok("mistakes do not count", H.step(-5, 9, "delete") == "delete"); DB.execute("delete from wk_review"); add(9000, "hv:gore:review"); add(8000, "hv:drugs:delete"); add(8 * 86400); add(7000, u=8); ok("cards, other parts, old ones, other people", H.step(-5, 9, "delete") == "delete"); ok("never less than the group wants", H.step(-5, 9, "ban") == "ban")
    # ---- media left out
    f = lambda i, **k: NS(file_id=i, file_unique_id="u" + i, **k); T = f("t"); o = lambda m: ("O", "O", "photo") if getattr(m, "photo", None) else None; mm = lambda **k: H.more_media(NS(**k), o)
    ok("as before", mm(photo=[f("p")])[0] == "O"); ok("nameless file", mm(document=f("d", file_name="a.JPG", file_size=9, thumbnail=T)) == ("d", "ud", "photo") and mm(document=f("d", file_name="x.mkv", file_size=9))[2] == "video"); ok("huge film: preview", mm(video=f("v", file_size=1 << 40, thumbnail=T))[0] == "t" and mm(document=f("d", file_name="x.mp4", file_size=1 << 40, thumbnail=T))[0] == "t")
    ok("other file", mm(document=f("d", file_name="x.zip", thumbnail=None)) is None and mm(document=f("d", file_name=None, thumbnail=T))[0] == "t"); ok("song cover", mm(audio=f("a", thumbnail=T))[0] == "t"); ok("paid", mm(paid_media=NS(paid_media=[NS(type="preview"), NS(photo=[f("q")])]))[0] == "q"); ok("quoted from another chat", mm(external_reply=NS(photo=[f("e")]))[0] == "e" and mm(external_reply=NS(sticker=f("s", is_animated=False, is_video=True)))[2] == "webm"); ok("text", mm(text="x") is None)
    main_ = sys.modules["__main__"]; main_.media_of = o; H.APP["media_of"] = o; H._wrap_media_of(); H._wrap_media_of(); ok("bot.py asks the new one", main_.media_of is H.APP["media_of"] and main_.media_of(NS(audio=f("a", thumbnail=T)))[0] == "t")
    # ---- the trained heads
    ok("heads: right size", all(len(v[0]) == (768 if k[0] == "b" else 1152) for k, v in H._heads().items()) and len(H._heads()) == 6); e = np.ones(768, np.float32) / 768 ** .5; ok("a number for each", set(H._p(e, "b")) == {"p_weapon", "p_violence", "p_drugs"})
    r = await see([frame(F(p_violence=.9))], [F(p_violence=.9)]); ok("both heads: removed %s" % (r,), r[:2] == ("removed", "violence") and not ASK); r = await see([frame(F(p_violence=.9))], [F(p_violence=.4)]); ok("one head only %s" % (r,), r[0] != "removed")
    r = await see([frame(F(p_violence=.6))], [F(p_violence=.95)]); ok("the big one alone asks Gemini %s" % (r,), r[0] == "card" and ASK == ["violence"]); r = await see([frame(F(p_drugs=.95, tobacco=.4))], [F(p_drugs=.95)], gemini=True); ok("a cigarette stays, whatever the heads say %s" % (r,), r[0] != "removed")
    r = await see([frame(F(drugs=.95, p_drugs=.02))], [F(drugs=.95, p_drugs=.03)]); ok("words say drugs, heads say no (a bottle of pills): not removed at once %s" % (r,), r[0] == "card" and ASK == ["drugs"]); r = await see([frame(F(weapon=.95, p_weapon=.05, p_violence=.05))], [F(weapon=.95, p_weapon=.05, p_violence=.05)], gemini=False); ok("and Gemini says no: card", r[0] == "card")
    r = await see([frame(F(p_weapon=.95)), frame(F(p_weapon=.1))], [F(p_weapon=.95), F()]); ok("a film: one frame is not enough %s" % (r,), r[0] != "removed"); r = await see([frame(F(p_weapon=.95)), frame(F(p_weapon=.6))], [F(p_weapon=.95), F()], gemini=True); ok("two frames and Gemini", r[0] == "removed" and ASK == ["weapon"]); r = await see([frame(F(p_weapon=.95)), frame(F(p_weapon=.6))], [F(p_weapon=.95), F()]); ok("a film, Gemini silent: card", r[0] == "card"); r = await see([frame(F(p_weapon=.95))], [F(p_weapon=.95)], {"hv_weapon": "off"}); ok("switched off", r[0] == "none"); r = await see([frame(F(p_weapon=.95))], [F(p_weapon=.95)], {"hv_weapon": "review"}); ok("only review", r[0] == "card")
    r = await see([frame(F(gore=.95))], [F(gore=.95, p_weapon=0, p_violence=0)]); ok("blood has no head: the descriptions decide", r[0] == "removed")
    # ---- the measured pictures, with the numbers of the cross-check (each picture judged by heads that never saw it)
    p = (sys.argv[1] if len(sys.argv) > 1 else "/home/claude/hvlab") + "/cv_all.npz"
    if os.path.isfile(p):
        z = np.load(p); R = collections.defaultdict(collections.Counter); hw = []
        for i, k in enumerate(z["K"]):
            if not z["ok"][i]: continue
            b, s_ = H._score(z["Xb"][i], B), H._score(z["Xs"][i], S)
            for c in H.HEADED: b["p_" + c] = float(z["b_" + c][i]); s_["p_" + c] = float(z["s_" + c][i])
            r = await see([frame(b)], [s_]); n = k.split("/")[1]; R[n][r[0] + ("?" if r[0] == "card" and ASK else "")] += 1
            if n[0] == "n" and n != "n_god" and r[0] == "removed": hw.append((str(k), r[1]))
        for d in sorted(R): print("  %-12s %s" % (d, dict(R[d])))
        N = sum(sum(R[d].values()) for d in R if d[0] == "n" and d != "n_god"); print("  harmless: %d, wrongly removed: %d %s" % (N, len(hw), hw)); ok("few mistakes", len(hw) <= 10 and N > 1500); ok("strong", R["v_fight"]["removed"] >= 80 and R["w_photo"]["removed"] >= 88)
    print("\n".join(bad)); print("RESULT hyper7: %s (%d checks)" % ("OK" if not bad else "FAIL", cnt[0]))
asyncio.run(main()); os._exit(bool(bad))
