package app.wakhan.music;

/** Geometry policy shared by the WebView inset listener and its contract tests. */
final class WakhanEdgeInsets {
    private WakhanEdgeInsets() {}

    static int bottomMargin(int sdk, int navigationBottom, int keyboardBottom, boolean keyboardVisible) {
        // Android 10 and older resize the window for IME. Android 11+ keep
        // the window full-height and resize the WebView exactly once here.
        if (sdk < 30) return keyboardVisible ? 0 : Math.max(0, navigationBottom);
        return Math.max(Math.max(0, navigationBottom), Math.max(0, keyboardBottom));
    }
}
