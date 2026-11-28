# Android canvas behind the status bar

The Android salon list previously started below a separate status-bar strip. The WebView now starts at the top of the window and the status bar stays transparent, with clock and system icons visible. Native top/cutout measurements provide CSS padding for controls; backgrounds extend to the top. A legacy salon-directory spacer is removed so it cannot leave another strip or add the inset twice.

The native listener retains side and bottom margins. API 24–29 keep window resize for the keyboard; API 30+ retain one native keyboard margin. This change does not hide system navigation. iOS keeps its current geometry; its CSS env fallback still applies, and its shell bundle is returned unchanged.

`android-edge-source/` contains reviewed source overlays, not an installer. Apply them to the current pending client project, together with the prior `client-source/` playback and salon-photo corrections. Preserve the current shell SHA in MANIFEST.json; its business-logic programs are unchanged on disk. Android adapts their CSS top-inset expressions when loading the trusted local bundle. Rebuild/sync only when a native release is requested. Do not deploy this as a server repair or overwrite the currently repaired backend.

Validation: 195 Node tests pass, shell validation passes, 33 compiled Java geometry cases pass, and Chromium checks cover five viewport/inset combinations with actual salon directory, room and Me CSS. Tests verify a y=0 directory background, safe control positions, shadow-root inheritance, rotation and a shorter keyboard viewport. Native Android framework compilation and physical-phone acceptance are still pending; no APK, IPA or replacement web bundle was built.

To rerun from the client project:

```sh
npm test
node scripts/validate-client.mjs
node tests/android-edge.browser.cjs
java -m jdk.compiler/com.sun.tools.javac.Main -d /tmp/wakhan-edge-java-classes android/app/src/main/java/app/wakhan/music/WakhanEdgeInsets.java tests/java/app/wakhan/music/EdgeInsetsTest.java
java -cp /tmp/wakhan-edge-java-classes app.wakhan.music.EdgeInsetsTest
```

Browser runner expects Playwright at the existing Codex runtime path and Chromium at `/usr/bin/chromium`.
