# mini app rev 34 — the approved light look built into the real mini app (started 29 Dec 2026 18:20)
Owner approved 9 sample screens (Design canvas 45ae3560-…): home, protect, queue, members, member card, games, stats, subscription, more.
Base: repo guardap/mini.html (sha fd6984f0…, same for rev 32 and 33), wmini.py rev 33, wmini_tr.py. Work files here in /home/claude/new36/m34.
## Plan
- art.py -> art/*.webp (served as /wk/gs/art/<VERSION>/<name>.webp; wmini registers GAMES_V["art"]; page: GV("art"), falls back to line icons)
- patch_wmini.py -> rev 34: art folder, queue counts + member count in /g/{cid}, new /g/{cid}/members list, member card extras (last seen, title/level, vip), lock icons, new UI texts (+ ps/en in wmini_tr.py)
- build_html.py -> mini.html rev 34: old css recoloured to the light palette + skin.css appended; new shell (red band, floating tab bar: home/protect/members/games/more), new.js replaces renderHome/loadGroup/queue/member/stats/games list; sub views open inside the current tab (subBox()); sections open as pages (openSection(key, filter)); Telegram BackButton on every sub page; fullscreen where Telegram allows
- shop, profile, private chats, staff, help: logic untouched, light colours only; reached from More
- tests: tests_mock.py harness (Playwright) at 320x568, 375x667, 390x844, 430x932, 360x800 android; old tests_mini_*.py adapted
- installer wakhan-guard-mini34.sh: derived from guardap/wakhan-guard-mini33.sh (works from rev 32 or 33; games archive r34 = r33 + wkgames/art), checker + reviewer
## Honest gaps to tell the owner
- "ویژه کردن" button: VIP is kept in a server-only module (wexceptions); only the badge is shown, no button. "ویژه" filter chip dropped.
- "قوانین گروپ" row: the bot has no rules text in the mini app -> row dropped.
- levels are the bot's titles (B.title_of), not numbers.
## State 29 Dec ~20:40
- Built: art.py -> art/ (56 webp, copy in repo guardap/art34), patch_wmini.py (+texts.json, 69 texts), skin.css, new.js, build_html.py. All three write into repo/guardap (mini.html, wmini.py, wmini_tr.py) from base commit 97dbc94.
- Tests in repo/guardap: tests_mini34.py (pages, sizes, back button, texts) OK; tests_mini34_api.py (new server parts on sqlite) OK; tests_chat_keyboard.py fa 0..12 (494/0) and with "fs" (494/0).
- Decided: app asks for full screen on phones; chat room padded by --fst; tiny threshold 260 in full screen.
- TODO: full-screen pictures of main pages; no-group and error states; shop order page; ps pictures; installer mini34 (from mini33; games archive r34 = r33 + wkgames/art + VERSION); check_installer; reviewer; commit + push; hand over.
## Handed over 29 Dec ~20:45 local
- code commit 300244873df3612b2f297f21aea63c1d614bbd9a; installer wakhan-guard-mini34.sh (see git log for commit + sha). Simulation in m34/sim (mk.sh 32|33, run.sh; start srv.py first). Reviewer: PASS.
- Waiting for the owner's server output (MINI34_LIVE or rollback lines). After it: games r33 (Fiskot/Ludo) need a NEW installer that accepts rev 34 files (old mini33/fin1 will refuse: hash check); najwa32 + status still pending.
- Not done in rev 34: VIP button, rules row, games leaderboard, inner redesign of shop (kept the approved flow in new colours).
