package com.gfstory.offline;

import android.app.Activity;
import android.os.Build;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.HashMap;
import java.util.Map;

/**
 * 少女前线 · 剧情阅读器（完全离线）
 *
 * 所有请求走 http://localhost/<path>，由 shouldInterceptRequest 直接从
 * assets/web/<path> 读取；读不到就返回 404，**没有任何磁盘缓存或网络回源**。
 * 外部链接一律拦截，不打开浏览器。
 */
public class MainActivity extends Activity {

    private static final String HOST = "localhost";

    private WebView web;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);

        requestWindowFeature(Window.FEATURE_NO_TITLE);
        getWindow().setFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN,
                WindowManager.LayoutParams.FLAG_FULLSCREEN);
        // 让内容真正铺满，包括摄像头挖孔区域
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
        } else {
            getWindow().getDecorView().setSystemUiVisibility(
                    View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                            | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                            | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        }
        if (Build.VERSION.SDK_INT >= 28) {
            getWindow().getAttributes().layoutInDisplayCutoutMode =
                    WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
        }

        web = new WebView(this);
        // 只有内置资源发生变化（chapters.json 大小改变）时才清一次缓存，
        // 其余情况沿用 WebView 缓存，避免每次启动无谓地重建。
        try {
            long fp = getAssets().open("web/chapters.json").available();
            android.content.SharedPreferences sp =
                    getSharedPreferences("gf_meta", MODE_PRIVATE);
            if (sp.getLong("web_fp", -1L) != fp) {
                web.clearCache(true);
                sp.edit().putLong("web_fp", fp).apply();
            }
        } catch (Exception ignored) {
        }
        web.setLayoutParams(new ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT));

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setLoadWithOverviewMode(true);
        s.setUseWideViewPort(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setCacheMode(WebSettings.LOAD_DEFAULT);
        s.setTextZoom(100);

        web.setWebViewClient(new LocalClient());
        web.setWebChromeClient(new WebChromeClient());
        web.setBackgroundColor(0xFF12141A);

        setContentView(web);
        hideSystemUi();

        if (state != null) {
            web.restoreState(state);
        } else if (assetExists("web/simulator.html")) {
            // 直接进入剧情：默认播放「开局剧情 · 第 1 节」，左上角菜单可切换章节
            web.loadUrl("http://" + HOST + "/simulator.html?story=startavg%2Fstart0.txt");
        } else {
            web.loadDataWithBaseURL(null,
                    "<html><body style=\"background:#12141A;color:#eee;"
                            + "font:16px/1.6 sans-serif;padding:2em\">"
                            + "安装包内缺少 web/simulator.html，资源不完整。"
                            + "</body></html>", "text/html", "utf-8", null);
        }
    }

    private void hideSystemUi() {
        View v = getWindow().getDecorView();
        if (Build.VERSION.SDK_INT >= 30) {
            WindowInsetsController c = v.getWindowInsetsController();
            if (c != null) {
                c.hide(WindowInsets.Type.systemBars());
                c.setSystemBarsBehavior(
                        WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
            }
        } else {
            v.setSystemUiVisibility(
                    View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                            | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                            | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                            | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                            | View.SYSTEM_UI_FLAG_FULLSCREEN
                            | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
        }
    }

    @Override
    public void onWindowFocusChanged(boolean focus) {
        super.onWindowFocusChanged(focus);
        if (focus) hideSystemUi();
    }

    private boolean assetExists(String path) {
        try {
            InputStream is = getAssets().open(path);
            is.close();
            return true;
        } catch (IOException e) {
            return false;
        }
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

    @Override
    public boolean onKeyDown(int keyCode, KeyEvent event) {
        if (keyCode == KeyEvent.KEYCODE_BACK) {
            if (web.canGoBack()) {
                web.goBack();
                return true;
            }
        }
        return super.onKeyDown(keyCode, event);
    }

    @Override
    protected void onDestroy() {
        if (web != null) {
            web.setWebViewClient(new WebViewClient());
            web.destroy();
            web = null;
        }
        super.onDestroy();
    }

    /** 只认 assets，未命中即 404；不落盘、不联网。 */
    private class LocalClient extends WebViewClient {

        @Override
        public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest req) {
            android.net.Uri uri = req.getUrl();
            if (uri == null || !HOST.equals(uri.getHost())) {
                return notFound();
            }
            String path = uri.getPath();
            if (path == null || path.isEmpty()) path = "/index.html";
            if (path.endsWith("/")) path += "index.html";

            // 禁止越界访问（../）
            if (!path.startsWith("/") || path.contains("..")) return notFound();

            try {
                return reply(path, getAssets().open("web" + path));
            } catch (IOException e) {
                return notFound();
            }
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
            android.net.Uri uri = req.getUrl();
            // 站内跳转放行，其它一律拦截（不打开外部浏览器）
            return !(uri != null && HOST.equals(uri.getHost()));
        }
    }

    private static WebResourceResponse notFound() {
        Map<String, String> h = new HashMap<>();
        h.put("Cache-Control", "no-store");
        return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found",
                h, new ByteArrayInputStream(new byte[0]));
    }

    private WebResourceResponse reply(String path, InputStream is) {
        WebResourceResponse r = new WebResourceResponse(mime(path), "utf-8", is);
        Map<String, String> h = new HashMap<>();
        // 文本/前端资源不缓存（便于更新），图片音视频长缓存
        String type = mime(path);
        boolean texty = type.contains("html") || type.contains("javascript")
                || type.contains("json") || type.contains("css")
                || type.startsWith("text/") || type.contains("wasm");
        h.put("Cache-Control", texty ? "no-cache, must-revalidate"
                : "public, max-age=31536000");
        r.setResponseHeaders(h);
        return r;
    }

    private static String mime(String path) {
        String p = path.toLowerCase();
        if (p.endsWith(".html") || p.endsWith(".htm")) return "text/html";
        if (p.endsWith(".js") || p.endsWith(".mjs")) return "application/javascript";
        if (p.endsWith(".css")) return "text/css";
        if (p.endsWith(".json")) return "application/json";
        if (p.endsWith(".txt") || p.endsWith(".lua")) return "text/plain";
        if (p.endsWith(".png")) return "image/png";
        if (p.endsWith(".jpg") || p.endsWith(".jpeg")) return "image/jpeg";
        if (p.endsWith(".webp")) return "image/webp";
        if (p.endsWith(".gif")) return "image/gif";
        if (p.endsWith(".svg")) return "image/svg+xml";
        if (p.endsWith(".mp3")) return "audio/mpeg";
        if (p.endsWith(".m4a")) return "audio/mp4";
        if (p.endsWith(".ogg") || p.endsWith(".oga")) return "audio/ogg";
        if (p.endsWith(".wav")) return "audio/wav";
        if (p.endsWith(".woff2")) return "font/woff2";
        if (p.endsWith(".woff")) return "font/woff";
        if (p.endsWith(".wasm")) return "application/wasm";
        if (p.endsWith(".ico")) return "image/x-icon";
        return "application/octet-stream";
    }
}