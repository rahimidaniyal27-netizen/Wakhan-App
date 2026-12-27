# One look for every section, and the room ticket photo

Patch against the 0.2.86 source (`delivery0286/Wakhan-0.2.86-source.zip`, folder `project`, branch `wakhan-0.2.86`).
Apply inside `project/`: `patch -p2 < unified-look-0286.patch`. No version bump and no release is included.

- `src/unified-look.css` (loaded last) holds the shared page background, main button, active tab, header icons and card glass.
  Home and games are iframes, so they carry `unified.css`; music is a shadow root, so its part is in `src/music-view.mjs`.
- Music keeps the song tint at the top of its page (owner's choice, 2026-12-27).
- Bottom bar and music page are readable on the light theme.
- Room ticket: the small square always shows the room photo; the ticket picture is only the ticket background (`sln3.js`, two changes declared in `tests/salon-patch-manifest.json`).
- Bottom bar icons (owner's pick, sample 1): home, music notes, rooms as a sofa, chat as two bubbles, me. The «با دوستان بشنو» tile in music uses the same sofa.
- Chat is dark only by design: it now keeps the dark values in every theme, so the light theme no longer gives it white icon tiles and dark names.
- The light theme "Ice White" (free_light) is hidden for this release (owner's choice, 2026-12-27): programs wkt.js, th3.js and settings3.js no longer offer it or the "follow the phone" switch, and anyone who had it sees the violet theme. The theme definition is kept; to bring it back, revert the 4 manifest entries for those programs and the last rule in src/unified-look.css.
- Bottom bar: the selected tab is a white-to-lavender pill with dark ink (#1a1240), same as the active chip (owner approved the sample 2026-12-27; src/shared-navigation.mjs).
