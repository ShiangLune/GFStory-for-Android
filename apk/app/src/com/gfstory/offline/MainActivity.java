package com.gfstory.offline;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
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
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.HashMap;
import java.util.Map;

/**
 * 少女前线 · 剧情阅读器
 *
 * 桌面端 UI + 强制横屏。所有本地请求走 http://localhost/<path>：
 *   1. assets/web/<path>  -> 内置资源（前端、剧情、立绘、BGM）
 *   2. 磁盘缓存
 *   3. 兜底回源 gfstory.pages.dev
 *
 * 若 assets 中没有 index.html（调试包），直接加载线上模拟器。
 */
public class MainActivity extends Activity {

    private static final String HOST = "localhost";
    private static final String ORIGIN = "https://gfstory.pages.dev";
    private static final String DEBUG_ENTRY = "/simulator?story=startavg%2Fstart0.txt";
    private static final long MAX_CACHE_BYTES = 24L * 1024 * 1024;

    private WebView web;
    private File cacheDir;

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
            // 内容铺满全屏，延伸到摄像头挖孔区域（横屏时位于短边）
            getWindow().getAttributes().layoutInDisplayCutoutMode =
                    WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
        }

        cacheDir = new File(getCacheDir(), "remote");
        if (!cacheDir.exists()) cacheDir.mkdirs();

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
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_ALWAYS_ALLOW);
        s.setTextZoom(100);

        web.setWebViewClient(new LocalClient());
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onConsoleMessage(android.webkit.ConsoleMessage cm) {
                android.util.Log.i("GFSTORY", cm.message()
                        + " @" + cm.lineNumber());
                return true;
            }
        });
        web.setBackgroundColor(0xFF12141A);

        setContentView(web);
        hideSystemUi();

        if (state != null) {
            web.restoreState(state);
        } else if (assetExists("web/simulator.html")) {
            // 直接进入剧情：默认播放「开局剧情 · 第 1 节」，左上角菜单可切换章节
            web.loadUrl("http://" + HOST + "/simulator.html?story=startavg%2Fstart0.txt");
        } else {
            web.loadUrl(ORIGIN + DEBUG_ENTRY);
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

    private class LocalClient extends WebViewClient {

        @Override
        public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest req) {
            Uri uri = req.getUrl();
            if (uri == null || !HOST.equals(uri.getHost())) return null;

            String path = uri.getPath();
            if (path == null || path.isEmpty()) path = "/index.html";
            if (path.endsWith("/")) path += "index.html";

            try {
                return reply(path, getAssets().open("web" + path));
            } catch (IOException ignored) { }

            File f = cacheFile(path);
            if (f != null && f.isFile() && f.length() > 0) {
                try {
                    return reply(path, new FileInputStream(f));
                } catch (IOException ignored) { }
            }

            byte[] data = fetchRemote(path);
            if (data == null) return null;
            if (f != null && data.length < MAX_CACHE_BYTES) {
                try {
                    FileOutputStream fo = new FileOutputStream(f);
                    fo.write(data);
                    fo.close();
                } catch (IOException ignored) { }
            }
            return reply(path, new ByteArrayInputStream(data));
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
            Uri uri = req.getUrl();
            if (uri != null && HOST.equals(uri.getHost())) return false;
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, uri));
            } catch (Exception ignored) { }
            return true;
        }
    }

    private File cacheFile(String path) {
        String name = path.substring(1).replace('/', '_');
        if (name.length() > 180) return null;
        return new File(cacheDir, name);
    }

    private byte[] fetchRemote(String path) {
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(ORIGIN + path).openConnection();
            c.setConnectTimeout(12000);
            c.setReadTimeout(30000);
            c.setInstanceFollowRedirects(true);
            c.setRequestProperty("User-Agent", "GFStoryOffline/1.0 (Android)");
            c.setRequestProperty("Accept-Encoding", "identity");
            if (c.getResponseCode() != 200) return null;
            InputStream is = c.getInputStream();
            ByteArrayOutputStream bos = new ByteArrayOutputStream();
            byte[] buf = new byte[16384];
            int n;
            while ((n = is.read(buf)) > 0) bos.write(buf, 0, n);
            is.close();
            return bos.toByteArray();
        } catch (Exception e) {
            return null;
        } finally {
            if (c != null) c.disconnect();
        }
    }

    private WebResourceResponse reply(String path, InputStream is) {
        String type = mime(path);
        WebResourceResponse r = new WebResourceResponse(type, "utf-8", is);
        Map<String, String> h = new HashMap<>();
        // 文本/前端资源不缓存（便于更新），图片音视频长缓存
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