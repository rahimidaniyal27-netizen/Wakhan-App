# wmafia.py — what the page needs to know beyond SPEC.md

Install: `import wmafia; wmafia.install(app, globals())` in web.py. Routes `/wk/api/s/mf/{new,join,rooms,state,act,sig}`. Saved rooms: `data/wmafia.json` next to web.py.

## 1. Actions: `POST act {code, a:{do, …}}` → `{ok, err?, v}` (the view comes with an error too; `v:null` after `leave`)
Seats are 0–15, a fixed spot on the table each. The target is always `t` = seat, an on/off switch is always `on` = true/false.

| do | fields | | do | fields |
|---|---|---|---|---|
| `seat` `give` `shoot` | `t` | | `vote` | `t` (the candidate on the screen), `on` |
| `kick` `host` | `t` = seat **or** `u` = uid | | `vote2` `shake` | `t` or `null` (take back) |
| `opts` | `opts:{size?,talk?,intro?,reveal?}`, intro `null` = automatic | | `sign` | `v`: 1 like, -1 dislike, 0 nothing |
| `stand` `start` `again` `leave` `done` `shield` | – | | `code` | `code` 1–4 |
| `hand` `mic` | `on` | | `night` | `k`, `t` (+ `code` / `real`), `t:null` takes it back |
| `say` | `text` | | | |

`kick` and `host` with `u` work for everybody in the room, with or without a seat; if both are sent, `u` counts. Better send `u`: a seat can have changed hands meanwhile.

`mic` is new (lobby and over): section 7 of the contract needs somebody to tell the server whose microphone is on.
Always send `t` with `vote`: a hand that comes too late is then refused (`target`) instead of hitting the next candidate.

## 2. `mine.can`: a list, one entry per possible action; what is not in it is refused
Always `do`; where it applies `t` = allowed seats, `cur` = current choice. Everybody also has `{do:'leave'}`.
```
{do:'say', to:'all'|'mafia'|'ocean'|'dead', max:160}
lobby  {do:'seat', t:[free places], cur:seat|null}   {do:'stand'} (only with a place)   {do:'mic', cur:bool}
       host: {do:'opts', cur:{size,talk,intro,reveal}, size:[6,8,10,12,14,16], talk:[30,45,60]}  {do:'kick', t, u}  {do:'host', t, u}  {do:'start', n}
over   {do:'mic', cur:bool}   host: {do:'again'}
turn   speaker: {do:'done'} {do:'give', t} {do:'shoot', t}   others: {do:'sign', cur:1|0|-1} {do:'hand', cur:bool}
bomb   {do:'shield'}   {do:'code', codes:[1,2,3,4]}
vote   {do:'vote', t:[candidate], cur:bool}   vote2 {do:'vote2', t:[defenders], cur:seat|null}   chaos {do:'shake', t, cur:seat|null}
night  {do:'night', k, t, n, cur}   n = how many targets at most
       k = shot block zod check pro ocean(+left): n 1, cur seat|null
       k = bomb: n 1, cur seat|null, codes:[1,2,3,4], code:1-4|null      -> send {k:'bomb', t:5, code:3}
       k = save: n 1 or 2, cur [seats]                                   -> send {k:'save', t:[3,7]}
       k = guns: n 2, cur [seats], real [bool…], stock = real ones left  -> send {k:'guns', t:[3,7], real:[true,false]}
```
Night choices take effect only when the night is over; until then every new one replaces the old one.
A spectator of a running game has `leave` and `say` (to `dead`), nothing else. A host without a place has the buttons of the host all the same.

## 3. Who is where: the table and the audience
- **Everybody comes in as a spectator** and then takes a place: `new` (the creator is host, without a seat), `join` in every phase, also in the middle of a game. Who belongs to the room already is back where they were; who left the running game comes back as the dead person of their seat.
- `me` = seat or **`null`** (spectator). `seats` always has 16 entries, entry s is place s, `null` = nobody there. **`opts.size` (6 8 10 12 14 16, new rooms 12) says how many places exist: 0 … size-1**; the rest is always `null`. All lists about places (`left`, `hands`, `vote`, `def`, `t` …) use these absolute numbers, with all the gaps, for the whole game; nothing is turned or moved together.
- `watch [{uid, name, on, mic?, pic?}]`: the audience, for everybody, in every phase, in the order they came. Who stands up goes to the end.
- `mine` of a spectator: `{role:null, side:null, alive:false, can}`. In the lobby `alive` is true for everybody with a place.
- `seat {t}` (lobby only) takes a free place or changes it. Two people tap the same one: the first gets it, the other gets `target`, and the view that comes with the error shows who sits there. `stand` goes back to the audience. A smaller `size` sends the people on the vanished places there too.
- Only people with a place play, 4 of them are enough, whatever the size. The host may watch. `again`: all back on their places, the audience may sit down now.
- **One room per person**: `new` and `join` leave the old room by themselves (lobby, audience, dead, over), so lock the button after the first tap. Only who is alive in a running game gets `in_room` + `code`. If the attempt fails, nobody loses the old place.
- **No sign of life** (no poll): a spectator is out of the room after 45 s in every phase (the host 120 s, he may be sending the link), a place in the lobby is free after 120 s. This happens only while somebody else is there: who opens a room and goes to send the link finds it as it was. The next poll of somebody who is out says `not_in_room`: send `join` with the same code once, they are a spectator then (`kicked`: stop).
- The host passes on when they are gone (left, out, after a game away for 120 s): to the next seat whose owner is online, then to the audience in its order, then to anybody.
- 40 spectators per room, then `full`. Seats do not matter for that.

## 4. View: exact shapes, and what was added
- `ver` is a personal number, different for everybody; a secret action of others does not move it. Send back what you got. Inside one room it only grows, also for those who sit down, stand up, leave and come back: ignore a view with a lower `ver` than the one on the screen (answers can overtake each other).
- `mine {role, side, alive, can, team?[{s,role}] (from night 0 on), picks?{by, shot, block, bomb}, allies?[seats], checks?[{n,t,r:'mafia'|'clean'|'blocked'}], gun?:true, gave?[{s,real}], bomb?{t,code}, left?}`; `left` = `{guns}` `{ocean}` `{self}` `{bomb}`: how many are still there (0 = used).
- `turn {seat, kind:'talk'|'chal'|'def'|'last', until, left, by? (who gave the challenge), skip? (absent: ends then)}`.
- `shot {from, t, real, side?}`: `phase` stays `talk`, `until` is the end of the 6 s, `turn.until` already contains them.
- `died [seats]` in `morning`. `bomb {t, step:null|'guard'|'code'|'end', who?, ok?, code?, guess?}` from the morning on.
- `vote {cand, hands, left, need, done:[{s,n,hands}]}` · `def [seats]` in `defence` and `vote2` · `vote2 {nap, need, hands?}` (nap = secret).
- `out {seat|null, need, totals:[{s,n,hands?}]}`; then phase `last` with `turn.kind 'last'`, `out` stays. `chaos {hands:{seat:seat}}`.
- `say [{i, ch, s, uid, name, x, at}]`, new = higher `i` in the same `ch`; `s` is `null` when a spectator wrote it. `opts` has `auto:true` while `intro` is automatic. `seats[].mic` and `watch[].mic` = microphone on (lobby, over), `seats[].side` of all in `over`.
- `pic` on `seats` and `watch`: the address of the person's own Telegram picture, `""` = show the first letter.
- `over {win:'m'|'c'|'z'|'draw', roles:[16], story}`. `log` (public) and `story` entries: `{at:'d2'|'n2', k, …}`.
  - log `k`: start{n} died{t[]} bomb{t} fire{s,t,real} shield{s} boom{s,ok} vote{done:[[s,n]]} out{s|null,totals} left{s} chaos shake{t[2]} over{win}
  - story `k`: block bomb{code} shot zod pro save{t[]} check guns{t[],real[]} ocean (all `s`, `t`, `r`) died{t[]} fire boom shield out{s,n} left shake. `r`: hit saved immune dropped guard self ok blocked mafia clean ally dead
- `new`, `join` and the first `state` (`v=0`) also bring `ice`. `new` takes `opts` like the action, e.g. `{chat, opts:{size:10}}`.
- `rooms?chat=` → `{rooms:[{code, host:uid, name, n, w, size, started, phase}], mine:{the same + chat}|null}`: lobbies and running games of the group (not those that are over), the last active one first. `name` = the host's, `n` = people with a place, `w` = spectators. Only who gave a sign of life counts: `n` and `w` 0 = nobody looks into this lobby at the moment, whoever joins becomes host. `mine` = the room I am in, with or without a seat, in any phase.
- `state?…&t=` and `act {code, a, t}`: `t` = the largest `at` of the texts the page has; then `say` holds only newer ones (the texts are two thirds of a view). Without `t`: the last 30.
- `state?…&w=` = longest wait in whole seconds, 2 … 20, 20 without it. If a proxy cuts long answers, ask for less.
- A poll that comes back at once without news means that the bot is going down: wait 1–2 s before the next one.

Errors: `auth`(401) `rate` `bad` `too_big` `server` · `no_room` `not_in_room` `not_member` `in_room`(+`code`) `kicked` `full`(40 spectators; `mic`: eight are on, or no place in the voice) · `phase` `host` `few` `dead`(also: only watching) `no`(not you, not now) `target` `stock`(real guns) `empty`. `started` does not exist any more.

Voice: hand `links {talk, next, all, room, deaf?}` to the voice module as it is (`voice.plan(v.links)`).
- `all` = the uids of everybody who takes part in the voice at this moment, me included: who is online, players first (also dead ones), then the audience in its order, **22 at most** (a phone cannot send to more). Whoever speaks is connected with all of them. By night `all` = `talk`: the living mafia; everybody else gets empty lists and `room:'none'`.
- `deaf:true` with empty lists: no place among the 22. Tell them that they can read and see, but not hear. It can change at any time, when somebody goes.
- Lobby and over: eight open microphones, with or without a place; who loses the place in the voice (somebody from further back sits down) loses the microphone too. Running game: nobody in the audience has one.
- `links.room` is never `ocean` (that chat is text only). Signals are delivered only to people in my `all` (`bye` always); others get `ok` all the same. The voice module must still cut the lines of the day to non-mafia when the night begins.

## 5. Rules that the contract leaves open
- The first speaker of the first talk is drawn by lot; every day the next living seat begins.
- The speaker has no like/dislike of their own; signs also work in the introduction, not during last words.
- After `give` nobody else can ask in this turn. If the chosen one leaves or is shot, the speaker may give again.
- No limit on challenges per day; an absent challenger is skipped like any absent speaker.
- Who is offline in the lobby or after the game loses their place among the 8 microphones, and the place in the voice until they are back.
- The bomb code counts with the first press. A guard who is the target cannot step in (they guess anyway); a block does not stop the shield of the next day.
- A block stops choices, not traits: the blocked guard still kills the zodiac, the blocked zodiac still survives the night.
- A blocked self-save, wake or gun counts as used; what the blocked gunner "gave" returns to the stock in the evening like any gun that was not fired. The page of a blocked person looks the same, except that nobody new becomes the ocean's friend.
- A real gun fired by a blocked holder is blank and gone.
- Guns and wakes of the last night count although the gunner or the ocean dies in it. Pro and ocean deaths cannot be saved.
- Mafia and bomber cannot aim at their own side; the pro, the detective, the zodiac and the ocean not at themselves.
- If the decider goes in the night, the chosen shot stays and passes to the next one. Every other choice by or for somebody who leaves is deleted.
- Only the bomber sees the code, the rest of the mafia see the target.
- A candidate needs half of those who live when the seconds are over. In the nap nobody can pick themselves.
- If only one defender is left in a nap, half of the living must be against them.
- A failed second vote shows its result for 8 s, a day without defence for 5 s.
- Chaos has no guns, no bomb, no vote.
- A decided game shows its morning, shot, bomb or last words first; from the decision on nobody can change the result.
- Dead people keep the secrets they had and learn nothing new. They share the chat `dead` with the audience; who comes later does not see what was written there before, who comes back sees what they could read when they left.
- A player who was only absent stays connected to the room. Several gone in the same moment count together.
- People away for more than 90 s get no card at `start` and do not come along with `again`. Who was kicked can come back after 120 s.
- Six texts in 10 s per person and room, leaving and coming back does not reset it.
- The host cannot kick anybody during a game.
- "Idle" means nobody polls and nobody acts. A lobby is closed when the last one leaves; if they only disappear, it stays open for the link for 30 min.
- Not only running rooms are saved, lobbies too (`state` 2; rooms saved by the version before the audience are dropped). A standstill of the whole bot for more than 3 s stops the clocks like a restart.

## 6. Changed so that no game can freeze
- Five days and nights in a row without anybody getting out → `draw` (four phones on a table would play for ever).
- A room whose state breaks by an error ends as a draw instead of standing still.

## 7. Balance (`python sim.py`: 3000 games per row; how well people read each other is tuned so that the fixed row 12 lands in the aim)
| n | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| citizens % | 45.9 | 56.2 | 63.5 | 39.5 | 45.5 | 56.9 | 50.4 | 39.4 | 45.1 | 50.5 | 55.4 | 43.0 | 50.1 |
| mafia % | 54.1 | 43.8 | 36.5 | 60.5 | 54.4 | 43.1 | 32.0 | 43.2 | 38.4 | 35.1 | 31.3 | 44.2 | 38.9 |
| zodiac % | – | – | – | – | – | – | 17.4 | 17.3 | 16.5 | 14.4 | 13.0 | 12.7 | 10.8 |

- Without a zodiac both aims together only allow 50–55 for the citizens. The numbers depend on the players: with weaker readers (`tell` .13) the citizens of row 12 win 36 %, with better ones (.19) 55 %; the other rows move along, their order stays roughly the same.
- Clearly off is 7 (mafia 60 %). Proposal, **not applied**: `capone mafia doctor detective pro` + 2 citizens (a simple mafia instead of the magician): 43 / 57. Of the decks tried none with two mafia got the citizens above 47 %, with one mafia they win 74 %.
- 6 is off to the other side (citizens 63 %), but the contract opens only 7–16 for changes; a fourth mafia in 14 would only turn the lean around (40 / 47 / 13).

## 8. Load (`/home/claude/agents/mfwatch/load.py`: real long polls over HTTP, 60 s, every player presses something every 6 s, every spectator writes every 30 s)
- 3 rooms, each 16 players and 40 spectators: 17 % of one core, 326 answers in a second (0.5 ms each). The slowest answer to a tap took 59 ms; what one person does is on all other screens after 70 ms, at the latest after 0.35 s (news wait up to 0.29 s on purpose).
- What is the same for everybody (`public()`, with the picture addresses) is made once per version, not once per person.
- A view with 56 people has 8–12 kB: about 21 kB/s for each phone in a lively game. Compressed it is a quarter of that: let the proxy in front do it for `application/json`.
