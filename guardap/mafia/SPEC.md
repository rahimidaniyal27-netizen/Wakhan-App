# Mafia «زودیاک» for the guard mini app — contract between engine, voice and page

Own implementation of the public «Zodiac» party-game scenario (rules only; no brand, no texts, no pictures of any existing app).
4–16 players at one table, up to 40 spectators around it, turn based talking with voice, challenge, like/dislike, sequential vote, defence, night with secret actions, bomb and guns.

## 1. Files
- `/home/claude/mafia/engine/wmafia.py` — pure engine + room store + aiohttp routes (`install(app, W)`), Python 3.10+, standard library + aiohttp only.
- `/home/claude/mafia/engine/test_wmafia.py` — tests (plain asserts, `python test_wmafia.py`), `/home/claude/mafia/engine/sim.py` — balance simulation.
- `/home/claude/mafia/voice/mfvoice.js` — voice module (browser, no libraries), plus its test page and test script.
- The page itself (HTML/CSS/pictures) is made by somebody else; do not write it.

## 2. Roles
ids: `capone` آل کاپن, `magician` شعبده‌باز, `bomber` بمب‌گذار, `mafia` مافیای ساده · `zodiac` زودیاک · `doctor` داکتر, `detective` کارآگاه, `pro` حرفه‌ای, `gunner` تفنگدار, `guard` محافظ, `ocean` اوشن, `citizen` شهروند
sides: `m` (mafia) · `z` (zodiac, plays alone) · `c` (citizens)

n = the people who have a place when the game starts, whatever the size of the table (section 4). Spectators get no card.

| n | mafia | zodiac | citizens |
|---|---|---|---|
| 4 | capone | – | doctor detective citizen |
| 5 | capone | – | doctor detective 2×citizen |
| 6 | capone | – | doctor detective pro 2×citizen |
| 7 | capone magician | – | doctor detective pro 2×citizen |
| 8 | capone magician | – | doctor detective pro 3×citizen |
| 9 | capone magician | – | doctor detective pro gunner 3×citizen |
| 10 | capone magician | zodiac | doctor detective pro gunner guard 2×citizen |
| 11 | capone magician bomber | zodiac | doctor detective pro gunner guard ocean 1×citizen |
| 12 | capone magician bomber | zodiac | doctor detective pro gunner guard ocean 2×citizen |
| 13 | " | " | … 3×citizen |
| 14 | " | " | … 4×citizen |
| 15 | capone magician bomber mafia | zodiac | … 4×citizen |
| 16 | " | " | … 5×citizen |
The table is a constant `ROLES[n]`; the simulation may propose changes for 7–16, the 12-player row is fixed.

### Abilities
- **capone** boss, decides the mafia shot. Detective result for him: "not mafia". If he is out, the decider is the next living one of magician, bomber, mafia.
- **magician** every night blocks one player (not the same player two nights in a row; not himself/his own side): that player's night ability does nothing tonight, and a gun he receives tonight (or holds the next day) is blank. A blocked player is NOT told; his choice is accepted and silently does nothing (detective: result `blocked` = "امشب جوابی نیامد"; that is the only visible sign).
- **bomber** once per game: puts a bomb on one living player (any side but his own) with a secret code 1–4, INSTEAD of the mafia shot of that night (if both are chosen, the bomb wins and the shot is dropped; the page shows this).
- **zodiac** shoots one player on even nights (night 2, 4, 6 …). Cannot die at night. Dies by vote, by a real gun, by the bomb, or by shooting the guard (then the guard lives and the zodiac dies). Detective result: "not mafia".
- **doctor** saves: with n ≥ 10 two players in nights 1–3 and one player later; with n < 10 always one. Himself only once per game. A saved player survives the mafia shot and the zodiac shot.
- **detective** one check per night: mafia yes/no (capone and zodiac: no).
- **pro** may shoot one player per night (or pass). Mafia hit → that one dies (doctor's save does not protect from the pro; keep it simple: only mafia/zodiac shots can be saved). Citizen chosen → the pro himself dies, the citizen lives. Zodiac chosen → nothing happens to either.
- **gunner** every night may hand out up to two guns to two different players (not himself): each marked real or blank; 2 real guns per game in total, blanks unlimited. Receivers only learn "you have a gun". A real gun whose holder dies that same night returns to the gunner's stock. Unfired guns are taken back at the end of the day; an unfired real one returns to the stock.
- **guard** passive: whoever of the zodiac shoots him dies instead (see zodiac). By day he may shield the bomb target (see bomb).
- **ocean** twice per game may wake one player: a citizen → both know each other as citizens from then on ("هم‌پیمان"); all of the ocean's friends know each other. Mafia or zodiac chosen → the ocean dies in the morning.
- Night resolution order: magician → (blocked marks) → bomb or mafia shot → zodiac → pro → doctor saves → detective → gunner → ocean → deaths. All night choices are made at the same time and can be changed until the time is over. The night always lasts the full time (no early end: that would leak which roles are gone).

## 3. Flow and times
Options set by the host in the lobby: `size` places at the table 6/8/10/12/14/16 (default 12) · `talk` 30/45/60 s (default 45) · `intro` introduction day on/off (default on for n ≥ 7) · `reveal` side of a removed player shown yes/no (default no).
Derived: challenge = 20/30/30 s, defence = talk, intro talk = 20 s.

`lobby` → `deal` 12 s (everybody sees only his own card)
→ if intro: `talk` with `day=0`: every seat 20 s, no challenge, no vote → `night` with `night=0`, 25 s: only the mafia see and talk to each other; nobody acts
→ without intro: directly `night` 0 (20 s)
→ day d = 1, 2, 3 …:
 1. `morning` 8 s: who died in the night (random order, no reason, no role; with `reveal` the side), who has a bomb in front of him. Night 0 has no deaths.
 2. `talk`: living seats in seat order; the first speaker moves on by one living seat every day. Sub-state `turn`: `{seat, kind:'talk'|'chal', until, left:[seats still to come]}`.
    - During a `talk` turn any other living player may ask for a challenge (`hand` on/off). The speaker may give it to one asker once per turn (`give`); the challenge turn (`kind:'chal'`) runs right after the speaker's own time (or after he ends it).
    - Everybody living may show like / dislike / nothing (`sign`), visible to all, cleared when the turn ends.
    - A player with a gun may fire once, only while he himself is speaking (talk or chal turn): `shoot` → sub-phase `shot` 6 s (all see who aimed at whom; real: target out and his side is always shown; blank: nothing happens), then the turn goes on. If the target was already the next speaker etc., the order is repaired.
    - The speaker can end his turn early (`done`). A speaker who is absent (no poll for 12 s) is skipped after 5 s.
 3. `bomb` (only if a bomb lies in front of a living player): first 10 s `step:'guard'` (all see "does the guard step in?"; if a living guard presses `shield` he becomes the one who guesses and is known to all as guard), then 15 s `step:'code'`: the one who guesses picks 1–4 (`code`). Right → nobody is hurt. Wrong or no answer → he is out. 6 s `step:'end'` shows the result. The guard step always lasts its full 10 s, whether a guard is alive or not (unless he presses).
 4. `vote`: candidates one after another in seat order, 4 s each (5 s if ≤ 8 living); every other living player may raise his hand (`vote` on/off) for as many candidates as he likes; hands are visible. ≥ half of the living players (`ceil(living/2)`) → goes to the defence.
 5. nobody → `out` 5 s with `seat:null`. Otherwise `defence`: each defender speaks `defence` seconds (kind `'def'`, no challenge, signs allowed).
 6. `vote2`: one defender: 8 s, visible hands, out with ≥ ceil(living/2). Two or more: "خواب نیم‌روزی" 12 s, every living player picks one of the defenders secretly (`vote2`), the most votes is out, a tie = nobody. Only the totals are shown afterwards.
 7. `out` 8 s: result; the removed player may speak his last words 15 s (`last`), he can end it early.
 8. win check → `night` d, 35 s.
- **Chaos** (`chaos`): whenever a day would begin (after `morning`) with exactly 3 living players and nobody has won: 90 s free talking for all three, each one may hold out a hand to one other (`shake` seat/null); a mutual handshake ends it at once: c+c → citizens win; a pair with a mafia member and without the zodiac → mafia wins; any pair with the zodiac → zodiac wins. No handshake in time → zodiac wins if alive, else mafia.
- **Win** (checked after every death): no mafia and no zodiac living → `c`. Zodiac dead and mafia ≥ citizens → `m`. Zodiac alive and living ≤ 2 → `z`. If nobody lives → `draw`.
  (With the zodiac alive the mafia cannot win by numbers.)
- `over`: winner side, all roles, a short list of what happened each night/day (who shot whom, saves, blocks, bomb, guns), and a table of points? — no points now. `again` by the host → same people back to the lobby.

## 4. People, presence, rules of the room
- Room: `code` (6 characters, no look-alikes), host, `chat_id` (the group it belongs to, or 0), options, the places at the table (0 … `size`-1, fixed spots, the same picture for everybody) and the audience.
- **Everybody comes in as a spectator** (link, group, code, in every phase; also whoever opens the room) and in the lobby chooses a free place (`seat`), changes it, or goes back to the audience (`stand`). Two people want the same place: the first one gets it. A smaller `size` sends the people on the vanished places to the audience.
- The host, with or without a place, sets the options, can remove somebody (`kick`), hand over (`host`), start with ≥ 4 people on places. Only they play; the audience watches and may sit down after `again`.
- Host gone → next one: who has a place and is online, in seat order; then the audience, online, in the order they came; then anybody. The last one leaves → room deleted. Rooms idle for 30 min in the lobby or 10 min after `over` are deleted.
- At most 40 spectators (error `full`; the seats do not matter). At most one room per person at a time: who is alive in a running game cannot go to another one (error `in_room` with the code of the old one), everybody else leaves the old room by joining or opening another one.
- Without a sign of life, while somebody else is there: a spectator is out of the room after 45 s, in the lobby a place is free after 120 s.
- Running game: `leave` = out at once (counts as dead, "بیرون رفت", side shown only with `reveal`); who comes back watches as the dead person of their seat. Absent for 90 s in a row while living → the same automatically. Coming back within that time continues normally.
- The dead and the audience see exactly what the living see in public (no roles; nothing betrays that something secret happened), cannot act, share one text chat (`dead`), the living do not see it. Who comes later does not see what was written there before.
- Text: `say` ≤ 160 characters, no `<>`, control and bidi-override characters stripped; scope: in talk/chal/def/last turns only by the one speaking (public bubble, for people without a microphone), in chaos by the three, in the night by the mafia among themselves and by ocean's friends among themselves, by the dead and the audience among themselves, in lobby and `over` by all, with or without a place. Rate limit 6 per 10 s.
- A restart of the bot: running rooms are saved as JSON to `data/wmafia.json` (atomic write, at most every 5 s and on change of phase) and restored; clocks continue with the time that was left.

## 5. HTTP
`install(app, W)` where `W` is web.py's globals dict: uses `W['check_init'](raw)` (returns the Telegram user dict or None) on header `X-Init-Data`, `W['J']`, `W['ice_servers'](uid)`, `W['v_member'](cid, uid)` (coroutine: is member of the group). Own rate limit (400 requests / 60 s per person). All under `/wk/api/mf/`:
- `POST new` `{chat?:int, opts?}` → view · `POST join` `{code}` → view (group room: `v_member` must be true, else error `not_member`) · `GET rooms?chat=` → lobbies and running games of that group `[{code, host, name, n (with a place), w (watching), size, started, phase}]` + `mine`, the room I am in
- `GET state?code=&v=<version>&s=<last signal id>&w=<seconds>` → long poll: answers at once if `ver != v` or there are signals for me, else waits up to `w` = 2 … 20 s (20 without it; for proxies that cut long answers). `{ok, v:<view>|null (null = nothing new), sig:[…], s:<last id>}`. Polling is also the presence sign.
- `POST act` `{code, a:{do:…}}` → `{ok, err?, v:view}` · `POST sig` `{code, to:uid, type:'offer'|'answer'|'ice'|'bye', data}` → ok (only between people of the same room who take part in the voice, section 7; max 64 kB; queue 200 per person)
- errors: HTTP 200 with `{ok:false, err:'…'}` except 401 for a bad sign-in.
Actions (`do`): `opts seat stand kick host start leave again say mic hand give done sign shoot shield code vote vote2 shake` and for the night `night` `{k:'shot'|'block'|'bomb'|'zod'|'save'|'check'|'pro'|'guns'|'ocean', t:seat|[seats]|null, code?, real?:[bool…]}`.

## 6. View (what one person gets)
```
{code, ver, now, host:uid, chat, opts, me:seat|null(spectator), mine:{role, side, alive, ...private}, phase, day, night, until,
 seats:[{s, uid, name, alive, on(online), mic?, pic?, left?, side?(only if shown), tag?('guard' if known)} or null, always 16; opts.size of them exist],
 watch:[{uid, name, on, mic?, pic?}] (the audience, in every phase),
 turn?, hands?[seats asking], signs?{seat:1|-1}, given?:seat, bomb?, vote?{cand, hands:[seats], done:[{s,n}]}, def?[seats], vote2?, out?, shot?, chaos?, say:[last bubbles], log:[public events], links:{…see 7}, over?{win, roles, story}}
```
A spectator has `me:null` and `mine:{role:null, side:null, alive:false, can}`: only the public things.
`mine` private parts: `team` (mafia: seats+roles of the team), `picks` (team choices at night), `allies` (ocean), `checks` (detective's history), `gun:true`, `left` (stocks: real guns, ocean wakes, self-save used, bomb used), `can` (list of what he may do right now, with the allowed targets). **`can` is the only thing the page relies on to show buttons.** Nothing secret may ever be in a view of somebody who must not know it — test this by comparing views of all seats and of the audience against the hidden state, the version numbers too.

## 7. Voice plan (`links`)
Mesh, but only where it is needed: `links = {talk:[uids whose microphone may be open now], next:[uids to connect in advance], all:[uids of everybody who takes part in the voice], room:'day'|'mafia'|'none', deaf?:true}` computed per viewer:
- A phone cannot send to very many people: at most 22 take part, who is online: the players first, also dead ones, then the audience in the order they came. The others have empty lists and `deaf:true`.
- talk/chal/def/last turn: `talk=[speaker]`, `next=[the following speaker]`; chaos: the three; lobby and `over`: up to 8 people who switched their microphone on, with or without a place; night: mafia among themselves only (`all` = `talk`); others `none`. The audience of a running game listens to the public speakers and hears nothing by night.
- The page connects me with everybody in `talk`+`next` (and if I am in it: with everybody in `all`).

## 8. Quality bar
- `test_wmafia.py`: every rule above has a test; every action is refused in the wrong phase / by the wrong person / dead people / for illegal targets; views leak nothing; 3000 random full games for every n = 4…16 end with a winner, without an exception and in finite steps (use a fake clock and a seeded random).
- `sim.py`: win rates per n with a simple sensible policy (detective speaks up, voters follow suspicion with noise); report the table; aim for citizens 40–55 %, mafia 35–50 %, zodiac 8–18 % where he exists; propose changes only if a row is clearly off.
- One process, asyncio, no threads; a 0.25 s ticker only while rooms are running; no blocking file writes longer than a few ms.
