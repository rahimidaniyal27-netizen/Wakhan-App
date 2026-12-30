"""rev 41: the voice room and the call inside the light mini app. python3 patch.py (once, on rev 40)"""
import re, os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
def edit(f, L):
    s = open(D + f, encoding="utf-8").read()
    for a, b in L:
        assert s.count(a) == 1, (f, a[:90], s.count(a)); s = s.replace(a, b)
    open(D + f, "w", encoding="utf-8").write(s)
edit("mini.html", [
 ('tgBack(RM ? roomBack : null); if (RM) RM.sheet = "";', 'tgBack(VBK || (RM ? roomBack : null)); if (RM) RM.sheet = "";'),
 ('let PL = null, RM = null, PSTART = "",', 'let PL = null, RM = null, PCALL = false, PSTART = "",'),
 ('if (st === "pc" && PSTART) openRoom(PSTART);', 'if (st === "pc" && PSTART) { openRoom(PSTART); if (PCALL) { PCALL = false; voice(V => V.join("p:" + PSTART)); } }'),
 ('if (!p && /^p[0-9a-f]{12}$/.test(sp)) { PSTART = sp.slice(1); return "pc"; }', 'if (!p && /^p[0-9a-f]{12}c?$/.test(sp)) { PSTART = sp.slice(1, 13); PCALL = sp.length === 14 && GV("voice") !== "0"; return "pc"; }\n  const vr = /^v_m(\\d{5,20})$/.exec(sp); if (!p && vr && GV("voice") !== "0") { PLAY = {voice: -Number(vr[1])}; return "games"; }'),
 ('  if (q.ludo && GV("ludo") !== "0") openLudo(q.ludo);\n', '  if (q.ludo && GV("ludo") !== "0") openLudo(q.ludo);\n  if (q.voice) voice(V => V.join("g:" + q.voice));\n'),
 ('let MAF = null, MRES = null,', '''/* -- the voice room of a group and the call of a private chat: a page and a green strip of this very page, so the sound goes on while one looks around. Loaded when it may be needed -- */
let VBK = null, VMOD = null, VTRY = 0;
function voiceLoad() { if (GV("voice") === "0") return Promise.reject(new Error("none")); return VMOD = VMOD || import("/wk/gs/voice/" + GV("voice") + "/voice.js" + (VTRY ? "?r=" + VTRY : "")).then(m => VMOD.v = m.VC).catch(e => { VMOD = null; VTRY++; throw e; }); }
function voice(f) { if (VMOD && VMOD.v) return f(VMOD.v); voiceLoad().then(f, () => toast(T("vc_net"))); }
const voiceMini = () => { if (VMOD && VMOD.v && VMOD.v.busy) VMOD.v.mini(); };
let MAF = null, MRES = null,'''),
 ('if (MAF || LUDO) return; haptic();      /* one game', 'if (MAF || LUDO) return; if (k === "mafia" && VMOD && VMOD.v && VMOD.v.busy) { VMOD.v.leave(); toast(T("vc_left")); }      /* the mafia table has its own microphone */ haptic();      /* one game'),
 ('document.body.append(box); frameFit(M); M.late', 'document.body.append(box); voiceMini(); frameFit(M); M.late'),
 ('delete window.mafiaHost; MAF = null; if', 'delete window.mafiaHost; MAF = null; voiceMini(); if'),
 ('if (k === "word" && GV("word") !== "0") return openWord(); haptic();', 'if (k === "word" && GV("word") !== "0") return openWord(); if (k === "voice" && GV("voice") !== "0") return voice(V => V.pick()); haptic();'),
 ('DR.set(R.id, $("ptx").value.trim()); location.href = "/wk/?old=1&call="', 'if (GV("voice") !== "0") { const o = R.mem.find(m => m.uid !== R.me); try { document.activeElement.blur(); } catch (e) {} return voice(V => V.join("p:" + R.id, {title: o && R.mem.length < 3 ? o.name : ""})); } DR.set(R.id, $("ptx").value.trim()); location.href = "/wk/?old=1&call="'),
 ("h(T(\"pc_join\")) + '</span></div>' : ''); hold(R);", "h(T(VMOD && VMOD.v && VMOD.v.key === \"p:\" + R.id ? \"vc_return\" : \"pc_join\")) + '</span></div>' : ''); hold(R);"),
 ('function renderGames() {\n', 'function renderGames() {\n  voiceLoad().catch(() => {});\n'),
])
s = open(D + "mini.html", encoding="utf-8").read()      # the strip follows when a chat opens or closes
for a in ("function openRoom(id) {\n", "function closeRoom() {\n"):
    assert s.count(a) == 1; s = s.replace(a, a + "  setTimeout(voiceMini, 0);" + (" voiceLoad().catch(() => {});" if "open" in a else "") + "\n")
open(D + "mini.html", "w", encoding="utf-8").write(s)
TX = """vc_t|اتاق صوتی|غږیزه خونه|Voice room
vc_gcall|تماس گروپی|ګروپي زنګ|Group call
vc_in|{n} نفر در|{n} کسان په|{n} people in
vc_n|{n} نفر|{n} کسان|{n} people
vc_wait|وصل می‌شود…|نښلېږي…|Connecting…
vc_now|حالا حرف می‌زند|اوس خبرې کوي|Speaking now
vc_calm|کسی حرف نمی‌زند|څوک خبرې نه کوي|Nobody is speaking
vc_calm_s|برای حرف زدن میکروفونت را باز کن|د خبرو لپاره خپل مایکروفون پرانیزه|Open your microphone to speak
vc_on|میکروفونت باز است، همه می‌شنوند|مایکروفون دې خلاص دی، ټول یې اوري|Your microphone is on, everybody hears you
vc_on1|میکروفونت باز است، {n} می‌شنود|مایکروفون دې خلاص دی، {n} یې اوري|Your microphone is on, {n} hears you
vc_off|میکروفونت بسته است، کسی نمی‌شنود|مایکروفون دې بند دی، څوک یې نه اوري|Your microphone is off, nobody hears you
vc_asking|به میکروفون اجازه بده…|مایکروفون ته اجازه ورکړه…|Allow the microphone…
vc_deny|اجازهٔ میکروفون داده نشد|مایکروفون ته اجازه ورنه کړل شوه|The microphone was not allowed
vc_lost|میکروفون قطع شد؛ یک بار صفحه را لمس کن|مایکروفون پرې شو؛ یو ځل پاڼه ولمسوه|The microphone stopped; touch the page once
vc_touch|برای شنیدن صدا یک بار صفحه را لمس کن|د غږ اورېدو لپاره یو ځل پاڼه ولمسوه|Touch the page once to hear the sound
vc_deaf|صدای همه را بسته‌ای|د ټولو غږ دې بند کړی|You turned the sound of everybody off
vc_hushed|ادمین میکروفونت را بسته است|اډمین ستا مایکروفون بند کړی|An admin closed your microphone
vc_net|اینترنت وصل نیست؛ دوباره کوشش می‌شود|انټرنېټ نشته؛ بیا هڅه کېږي|No connection; trying again
vc_k_ear|صدا|غږ|Sound
vc_k_add|دعوت|بلنه|Invite
vc_k_open|باز کردن|خلاصول|Turn on
vc_k_close|بستن|بندول|Turn off
vc_k_small|کوچک|کوچنی|Minimise
vc_k_chat|چت|چټ|Chat
vc_k_out|خروج|وتل|Leave
vc_k_end|قطع|پرېکول|End
vc_ring|زنگ زده شد، منتظر جواب…|زنګ ووهل شو، ځواب ته په تمه…|Ringing, waiting for an answer…
vc_link|وصل می‌شود…|نښلېږي…|Connecting…
vc_noans|جواب نداد|ځواب یې ور نه کړ|No answer
vc_over|تماس با {n} تمام شد|له {n} سره زنګ پای ته ورسېد|The call with {n} ended
vc_with|تماس با {n}|له {n} سره زنګ|Call with {n}
vc_talks|{n} حرف می‌زند|{n} خبرې کوي|{n} is speaking
vc_mute|برای خودم بی‌صدا کن|زما لپاره یې بې غږه کړه|Mute for me
vc_unmute|صدایش را باز کن|غږ یې خلاص کړه|Unmute
vc_hush|میکروفونش را ببند|مایکروفون یې بند کړه|Close their microphone
vc_free|اجازهٔ حرف زدن بده|د خبرو اجازه ورکړه|Let them speak
vc_kick|از اتاق بیرون کن (10 دقیقه)|له خونې یې وباسه (10 دقیقې)|Remove from the room (10 minutes)
vc_post|دعوت در گروپ|په ګروپ کې بلنه|Invite in the group
vc_share|فرستادن لینک به دوست|ملګري ته لینک لېږل|Send the link to a friend
vc_posted|دعوت در گروپ فرستاده شد|بلنه په ګروپ کې ولېږل شوه|The invitation is in the group
vc_rang|دوباره زنگ زده شد|بیا زنګ ووهل شو|Called again
vc_none|هنوز در گروپی نیستی که این ربات را داشته باشد|لا په داسې ګروپ کې نه یې چې دا بوټ ولري|You are not in a group with this bot yet
vc_empty|خالی|تش|Empty
vc_return|برگشت به تماس|زنګ ته ستنېدل|Back to the call
vc_left|از اتاق صوتی بیرون شدی؛ مافیا صدای خودش را دارد|له غږیزې خونې ووتلې؛ مافیا خپل غږ لري|You left the voice room; Mafia has its own voice
vc_game|اول بازی را ببند|لومړی لوبه وتړه|Close the game first
vc_e_full|اتاق پر است|خونه ډکه ده|The room is full
vc_e_member|تو عضو این گروپ یا چت نیستی|ته د دې ګروپ یا چټ غړی نه یې|You are not a member here
vc_e_out|ادمین تو را بیرون کرد؛ 10 دقیقه بعد دوباره بیا|اډمین وایستلې؛ 10 دقیقې وروسته بیا راشه|An admin removed you; come back in 10 minutes
vc_e_moved|این اتاق را در گوشی یا پنجرهٔ دیگری باز کردی|دا خونه دې په بل ټیلیفون یا کړکۍ کې خلاصه کړه|You opened this room on another phone or window
vc_e_taken|این جایگاه گرفته شد|دا ځای ونیول شو|This seat was taken
vc_e_right|این شخص هم‌رتبه یا بالاتر از توست|دا کس ستا هم‌رتبه یا لوړ دی|This person has the same or a higher rank
vc_e_told|تازه دعوت فرستاده شد؛ 10 دقیقه بعد دوباره|بلنه همدا اوس ولېږل شوه؛ 10 دقیقې وروسته بیا|Already invited; try again in 10 minutes
vc_e_rang|تازه زنگ زده شد؛ کمی صبر کن|همدا اوس زنګ ووهل شو؛ لږ صبر وکړه|Just called; wait a little
vc_e_note|ربات نتوانست در گروپ بنویسد|بوټ په ګروپ کې ونه شو لیکلای|The bot could not write in the group
vc_e_gone|اتاق بسته شد|خونه وتړل شوه|The room closed
vc_e_auth|مینی‌اپ را ببند و دوباره باز کن|مینی اپ وتړه او بیا یې خلاص کړه|Close the app and open it again"""
fa, tr = [], []
for l in TX.split("\n"):
    k, a, b, c = l.split("|"); fa.append('"%s": "%s"' % (k, a)); tr.append("%s|%s|%s" % (k, b, c))
edit("wmini.py", [
 ("MINI_REV = 40\n", "MINI_REV = 41\n"),
 ('UI = {"a_auto": ', "UI = {" + ", ".join(fa) + ',\n      "a_auto": '),
 ('fullmatch(r"gm?\\d+|p[0-9a-f]{12}|', 'fullmatch(r"gm?\\d+|v_m\\d{5,20}|p[0-9a-f]{12}c?|'),
 ('for k in ("ludo", "mafia", "fisk", "chess", "quiz", "word"):\n        n = ', 'for k in ("ludo", "mafia", "fisk", "chess", "quiz", "word", "voice"):\n        n = '),
 ('''    try:
        return len(W["v_room"]("p:" + rid)["peers"]) if W["VROOMS"].get("p:" + rid) else 0
    except Exception:
        return 0
''', '''    n = 0
    try:
        n = len(W["v_room"]("p:" + rid)["peers"]) if W["VROOMS"].get("p:" + rid) else 0      # somebody whose old page is still open
    except Exception:
        pass
    try:
        import wvoice
        return n + (wvoice.V.count("p:" + rid) if wvoice.V else 0)
    except Exception:
        return n
'''),
])
edit("wmini_tr.py", [('_UI = """\n', '_UI = """\n' + "\n".join(tr) + "\n")])
print("OK rev 41")
