# One look for every section, and the room ticket photo

Patch against the 0.2.86 source (`delivery0286/Wakhan-0.2.86-source.zip`, folder `project`, branch `wakhan-0.2.86`).
Apply inside `project/`: `patch -p2 < unified-look-0286.patch`. No version bump and no release is included.

- `src/unified-look.css` (loaded last) holds the shared page background, main button, active tab, header icons and card glass.
  Home and games are iframes, so they carry `unified.css`; music is a shadow root, so its part is in `src/music-view.mjs`.
- Music keeps the song tint at the top of its page (owner's choice, 2026-12-27).
- Bottom bar and music page are readable on the light theme.
- Room ticket: the small square always shows the room photo; the ticket picture is only the ticket background (`sln3.js`, two changes declared in `tests/salon-patch-manifest.json`).
