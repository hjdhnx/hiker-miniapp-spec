package com.juyue.htmlui;

import android.app.Activity;
import android.content.Context;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.widget.Toast;
import java.lang.ref.WeakReference;
import java.lang.reflect.Method;
import java.net.URI;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import android.content.res.AssetManager;
import org.json.JSONObject;

/** Runtime 0.2. No manifest component, refresh, service or blocking UI calls. */
public final class HtmlUi {
    public static final String VERSION = "0.2";
    private static final String TAG = "HtmlUi";
    private static volatile String error = "";
    private HtmlUi() {}

    /** Queues a dialog. Return is a host-consumed no-op URL, NOT proof of rendering. */
    public static String open(String configJson) {
        return enqueue(configJson) ? "hiker://empty" : "toast://HTML页面配置无效或无法排队";
    }

    /** Side-effect-only API; ignore result, never use this JSON as a navigation URL. */
    public static String show(String configJson) {
        return enqueue(configJson) ? "{\"ok\":true,\"state\":\"queued\",\"runtime\":\"0.2\"}"
                : "{\"ok\":false,\"state\":\"rejected\",\"runtime\":\"0.2\"}";
    }

    public static String demo() { return open("{\"demo\":true}"); }

    private static JSONObject prepare(Activity activity, String json) throws Exception {
        JSONObject cfg = new JSONObject(json);
        if (cfg.optBoolean("demo", false)) {
            File root = (File) HtmlPageDialog.class.getMethod("rootDir", Activity.class, String.class)
                    .invoke(null, activity, "html-ui-demo");
            copyAssets(activity.getAssets(), "html-ui-demo", root);
            cfg.put("ruleId", "html-ui-demo");
            cfg.put("root", root.getCanonicalPath());
            cfg.put("entry", "index.html");
            cfg.put("title", "HTML UI 0.2 预览");
            cfg.remove("html");
        }
        return cfg;
    }

    private static void copyAssets(AssetManager assets, String path, File target) throws Exception {
        String[] children = assets.list(path);
        if (children != null && children.length != 0) {
            if (!target.isDirectory() && !target.mkdirs()) throw new IllegalStateException("asset directory");
            for (String name : children) copyAssets(assets, path + "/" + name, new File(target, name));
        } else {
            InputStream in = assets.open(path);
            try {
                FileOutputStream out = new FileOutputStream(target);
                try {
                    byte[] bytes = new byte[16384]; int size;
                    while ((size = in.read(bytes)) != -1) out.write(bytes, 0, size);
                } finally { out.close(); }
            } finally { in.close(); }
        }
    }

    public static String lastError() { return error; }

    private static boolean enqueue(String json) {
        try {
            if (json == null || json.length() > 4 * 1024 * 1024)
                throw new IllegalArgumentException("config size");
            JSONObject cfg = new JSONObject(json);
            if (!cfg.optBoolean("demo", false) && !(cfg.opt("html") instanceof String)
                    && !(cfg.opt("root") instanceof String && cfg.opt("entry") instanceof String))
                throw new IllegalArgumentException("html or root/entry required");
            final String config = cfg.toString();
            error = "";
            boolean accepted = new Handler(Looper.getMainLooper()).post(new Runnable() {
                @Override public void run() {
                    Activity activity = null;
                    try {
                        activity = currentActivity();
                        if (!usable(activity)) throw new IllegalStateException("no usable Activity");
                        final Activity owner = activity;
                        final WeakReference<Activity> ref = new WeakReference<Activity>(owner);
                        new Thread(new Runnable() {
                            @Override public void run() {
                                try {
                                    final String prepared = prepare(owner, config).toString();
                                    new Handler(Looper.getMainLooper()).post(new Runnable() {
                                        @Override public void run() {
                                            Activity a = ref.get();
                                            try {
                                                if (!usable(a)) throw new IllegalStateException("Activity closed");
                                                HtmlPageDialog.open(a, prepared);
                                            } catch (Throwable failure) { failed("open", failure, a); }
                                        }
                                    });
                                } catch (final Throwable failure) {
                                    failed("assets", failure, null);
                                    new Handler(Looper.getMainLooper()).post(new Runnable() {
                                        @Override public void run() { failed("assets", failure, ref.get()); }
                                    });
                                }
                            }
                        }, "HtmlUi-prepare").start();
                    } catch (Throwable failure) { failed("open", failure, activity); }
                }
            });
            if (!accepted) error = "open: main queue rejected";
            return accepted;
        } catch (Throwable failure) {
            failed("config", failure, null);
            return false;
        }
    }

    // Verified in baseline classes2.dex and evidence/ActivityManager.java; no guessed class.
    private static Activity currentActivity() throws Exception {
        Class<?> manager = Class.forName("com.example.hikerview.ui.ActivityManager");
        Object instance = manager.getMethod("getInstance").invoke(null);
        return (Activity) manager.getMethod("getCurrentActivity").invoke(instance);
    }

    private static boolean usable(Activity activity) {
        return activity != null && !activity.isFinishing() && !activity.isDestroyed();
    }

    /** Accept only direct http(s), optionally prefixed video://. true means queued only.
     * Host PlayerChooser may honor the user's configured external player preference.
     * No intent/file/content, lazyRule, JSON playlist or header mini-language in v0.2.
     */
    public static boolean play(Activity activity, String title, String url) {
        try {
            final String source = mediaUrl(url);
            if (!usable(activity)) throw new IllegalStateException("no usable Activity");
            final WeakReference<Activity> ref = new WeakReference<Activity>(activity);
            final String caption = title == null ? "" : title;
            boolean accepted = new Handler(Looper.getMainLooper()).post(new Runnable() {
                @Override public void run() {
                    Activity owner = ref.get();
                    try {
                        if (!usable(owner)) throw new IllegalStateException("Activity closed");
                        Class<?> chooser = Class.forName("com.example.hikerview.ui.video.PlayerChooser");
                        Method start = chooser.getMethod("startPlayer", Context.class, String.class, String.class);
                        start.invoke(null, owner, caption, source);
                    } catch (Throwable failure) { failed("play", failure, owner); }
                }
            });
            if (!accepted) error = "play: main queue rejected";
            return accepted;
        } catch (Throwable failure) { failed("play", failure, null); return false; }
    }

    private static String mediaUrl(String input) throws Exception {
        if (input == null || input.length() > 32768 || !input.equals(input.trim()))
            throw new IllegalArgumentException("invalid URL");
        String url = input.startsWith("video://") ? input.substring(8) : input;
        for (int i = 0; i < url.length(); i++)
            if (Character.isWhitespace(url.charAt(i)) || Character.isISOControl(url.charAt(i)))
                throw new IllegalArgumentException("URL contains whitespace");
        if (url.contains("@rule=") || url.contains("@lazyRule=") || url.contains(";{") || url.contains("#"))
            throw new IllegalArgumentException("URL mini-language unsupported");
        URI parsed = new URI(url);
        if (!("https".equalsIgnoreCase(parsed.getScheme()) || "http".equalsIgnoreCase(parsed.getScheme()))
                || parsed.getHost() == null || parsed.getRawUserInfo() != null)
            throw new IllegalArgumentException("only direct http(s) media allowed");
        return url;
    }

    private static void failed(String stage, Throwable failure, Activity activity) {
        // Never log rule HTML, remote URLs, tokens or exception messages containing them.
        error = stage + ": " + failure.getClass().getSimpleName();
        Log.e(TAG, error);
        if (usable(activity) && Looper.myLooper() == Looper.getMainLooper())
            Toast.makeText(activity, "HTML页面操作失败：" + stage, Toast.LENGTH_SHORT).show();
    }
}
