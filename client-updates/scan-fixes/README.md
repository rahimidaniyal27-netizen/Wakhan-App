# Scan fixes for the version after 0.2.86

Order, inside the extracted `Wakhan-0.2.86-source.zip`:

1. `git apply -p2 unified-look-0286.patch` (branch `claude/project-thread-q6o9hu`, commit 9f7170a)
2. `git apply scan-fixes-0286.patch`
3. `python3 shell-edits.py` (shell edits, manifest and shell sha256)
4. `python3 i18n-edits.py` (wording in the translation files)

Rebuilding in this order was checked to give the tested tree (222 of 222 tests). No version bump is included.

- Outage guard: far fewer requests while the server is down.
- Android: camera and location permissions; look of push notifications.
- YouTube in Music: sound only again (owner, 2026-12-27), keeps playing when the player page is shrunk; unplayable songs are skipped.
- Room player: no «error 2» from an empty player, and one song's error no longer locks the next song.
- Room capsule on the right in every language; reading direction of wallet, shop, subscription, settings, profile.
- Rooms are called «اتاق» everywhere; «همه» is «All» in English; login page texts no longer overlap.
- Google button on iPhone follows the server flag for the platform.

Android push also needs `android/app/google-services.json` (package `app.wakhan.music`) at build time, and
`server-updates/push-0042/install.sh` on the server. iPhone push needs a paid Apple Developer account.
