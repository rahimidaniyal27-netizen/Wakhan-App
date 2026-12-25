# Mafia for the guard bot
- `SPEC.md`, `engine/NOTES.md`: rules and the interface between server, voice and page
- `engine/wmafia.py`: rules, rooms, long polls (aiohttp, no other library); `python test_wmafia.py`, `python sim.py`
- `voice/mfvoice.js`: turn based voice (WebRTC mesh)
- `page/`: the page (table from above, everybody with the own Telegram picture); `build.py` puts it together with its sounds (`snd/make.py`) and the role portraits
- `dev/`: test stand, real Chrome pages against the real server (`dev.py`, `t2` … `t13`), `film1.py` films a game
- `r28/`: how it gets into the red mini app, into the groups and into the installer
The `web3`, `/home/claude/...` paths in the scripts are those of the workshop.
