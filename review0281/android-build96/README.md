# Android 0.2.81 / build96

Built from the current pending client, preserving the reviewed salon native playback, repeat and photo corrections; includes the measured Android top canvas changes. GitHub Actions run 46186777332 passed full release compilation, 195 client tests and 33 Java geometry cases. The release artifact was downloaded, reopened and checked against its source hash, embedded shell, native classes and status-bar config. Five Chromium layout viewport cases passed. Physical-phone acceptance remains pending.

Release: https://github.com/rahimidaniyal27-netizen/Wakhan-App/releases/tag/android-0.2.81-beta

The CI APK is deliberately unsigned because the original update certificate's private key stays on the owner's server. Do not install the unsigned artifact or sign it with a new key. Run `publish-android96.py --apply` on the owner server to download the pinned APK, verify package/build and source-shell checksum, sign with `/opt/wakhan-android/keys/release.properties`, match the existing registered certificate, back up and atomically replace the Android download. Actual local HTTP delivery must match the signed APK; failure restores the prior download. Seven publisher tests cover publish/rollback, delivery/write failure, newer-build rejection, certificate rejection, read-only preflight and shell mismatch.

Only `releases/Wakhan.apk` and Android-specific `releases/latest-android.json` change. Global `latest.json` stays at the matching iPhone release; no backend, database, source project, email, browser, services, SSH or VPN modifications. No iPhone binary was created. Publication and signing on the owner server have not yet happened in this task.

User delivery after the owner command succeeds: https://music.kabulcafe.uk/download/Wakhan.apk?build=96
