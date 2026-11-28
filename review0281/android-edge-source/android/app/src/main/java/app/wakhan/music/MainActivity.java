package app.wakhan.music;

import android.os.Build;
import android.os.Bundle;
import android.webkit.WebView;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowCompat;
import androidx.core.view.WindowInsetsCompat;
import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    private boolean keyboardWasVisible;
    private int lastSafeTop = -1, lastSafeWidth = -1;

    @SuppressWarnings("deprecation")
    private void edgeCanvas() {
        WindowCompat.setDecorFitsSystemWindows(getWindow(), false);
        getWindow().setStatusBarColor(android.graphics.Color.TRANSPARENT);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            getWindow().setStatusBarContrastEnforced(false);
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            WindowManager.LayoutParams attributes = getWindow().getAttributes();
            attributes.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
            getWindow().setAttributes(attributes);
        }
    }

    private void publishSafeTop(WebView web, int top) {
        int width = web.getWidth();
        if (width <= 0 || (lastSafeTop == top && lastSafeWidth == width)) return;
        lastSafeTop = top;
        lastSafeWidth = width;
        float density = getResources().getDisplayMetrics().density;
        String frame = "{\"width\":" + (width / density) + ",\"top\":" + (top / density)
            + ",\"right\":0,\"bottom\":0,\"left\":0}";
        web.post(() -> web.evaluateJavascript(
            "window.dispatchEvent(new CustomEvent('wakhanSafeArea',{detail:" + frame + "}));", null));
    }

    private void observeKeyboardVisibility(WebView web, boolean visible) {
        // Consuming IME insets can hide the transition from Capacitor's keyboard plugin.
        // Forward the existing hide event only after a real visible -> hidden transition.
        boolean wasVisible = keyboardWasVisible;
        keyboardWasVisible = visible;
        if (wasVisible && !visible) {
            web.post(() -> {
                // A fast reopen must not receive a queued hide from the previous keyboard.
                if (!keyboardWasVisible) {
                    web.evaluateJavascript("window.dispatchEvent(new Event('keyboardDidHide'));", null);
                }
            });
        }
    }

    @Override public void onResume() { super.onResume(); getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); }
    @Override public void onPause() { getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON); super.onPause(); }
    @Override public void onCreate(Bundle savedInstanceState) {
        registerPlugin(WakhanVaultPlugin.class);
        registerPlugin(WakhanLocalePlugin.class);
        registerPlugin(WakhanSignInPlugin.class);
        registerPlugin(WakhanAudioSessionPlugin.class);
        registerPlugin(WakhanMusicPlugin.class);
        registerPlugin(WakhanDownloadsPlugin.class);
        super.onCreate(savedInstanceState);
        View web = getBridge().getWebView();
        web.setBackgroundColor(android.graphics.Color.rgb(7, 16, 25));
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            getBridge().getWebView().setRendererPriorityPolicy(WebView.RENDERER_PRIORITY_IMPORTANT, false);
        }

        edgeCanvas();
        getWindow().setSoftInputMode(Build.VERSION.SDK_INT < Build.VERSION_CODES.R
            ? WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE
            : WindowManager.LayoutParams.SOFT_INPUT_ADJUST_NOTHING);
        ViewCompat.setOnApplyWindowInsetsListener(web, (v, insets) -> {
            Insets bars = insets.getInsets(WindowInsetsCompat.Type.systemBars() | WindowInsetsCompat.Type.displayCutout());
            Insets ime = insets.getInsets(WindowInsetsCompat.Type.ime());
            observeKeyboardVisibility((WebView) v, insets.isVisible(WindowInsetsCompat.Type.ime()));
            ViewGroup.LayoutParams lp = v.getLayoutParams();
            if (lp instanceof ViewGroup.MarginLayoutParams) {
                ViewGroup.MarginLayoutParams m = (ViewGroup.MarginLayoutParams) lp;
                int bottom = WakhanEdgeInsets.bottomMargin(Build.VERSION.SDK_INT, bars.bottom, ime.bottom,
                    insets.isVisible(WindowInsetsCompat.Type.ime()));
                if (m.topMargin != 0 || m.bottomMargin != bottom || m.leftMargin != bars.left || m.rightMargin != bars.right) {
                    // Background reaches the clock. Controls receive top padding
                    // in CSS; side/navigation/keyboard geometry keeps one owner.
                    m.setMargins(bars.left, 0, bars.right, bottom);
                    v.setLayoutParams(m);
                }
            }
            publishSafeTop((WebView) v, bars.top);
            // The WebView has already been resized by the margins above. Pass
            // explicit zero insets so Chromium does not subtract them again.
            // CONSUMED can leave stale CSS safe-area values in recent WebViews.
            return new WindowInsetsCompat.Builder(insets)
                .setInsets(
                    WindowInsetsCompat.Type.systemBars() | WindowInsetsCompat.Type.displayCutout() | WindowInsetsCompat.Type.ime(),
                    Insets.of(0, 0, 0, 0)
                )
                .build();
        });
        ViewCompat.requestApplyInsets(web);
    }
}
