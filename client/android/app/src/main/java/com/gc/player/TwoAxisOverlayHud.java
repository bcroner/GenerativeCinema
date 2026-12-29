package com.gc.player;

import android.app.Activity;
import android.content.Context;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Handler;
import android.os.Looper;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.TextView;
import org.json.JSONObject;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * TwoAxisOverlayHud - Live Fire TV / vSeeBox 10-foot UI Metadata Overlay
 * Polls GET /scene.json and renders active OCEAN Archetype, Terminal Outcome,
 * Illogicality Index (Lambda), World Logic Hash, and 9.1 Spatial Audio badge.
 */
public class TwoAxisOverlayHud {
    private final Context context;
    private final String sceneJsonUrl;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private TextView hudView;
    private volatile boolean polling = false;

    public TwoAxisOverlayHud(Context context, String serverBaseUrl) {
        this.context = context;
        String base = serverBaseUrl.endsWith("/")
            ? serverBaseUrl.substring(0, serverBaseUrl.length() - 1)
            : serverBaseUrl;
        this.sceneJsonUrl = base + "/scene.json";
    }

    public void attachToActivity(Activity activity) {
        if (activity == null) return;
        mainHandler.post(() -> {
            ViewGroup root = activity.findViewById(android.R.id.content);
            if (root != null) {
                attachToContainer(root);
            }
        });
    }

    public void attachToContainer(ViewGroup container) {
        if (container == null || hudView != null) return;

        hudView = new TextView(context);
        hudView.setTextColor(Color.WHITE);
        hudView.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        hudView.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        hudView.setPadding(28, 20, 28, 20);
        hudView.setLineSpacing(6f, 1.0f);

        GradientDrawable bg = new GradientDrawable();
        bg.setColor(Color.argb(205, 14, 20, 30));
        bg.setCornerRadius(14f);
        bg.setStroke(2, Color.argb(220, 72, 210, 145));
        hudView.setBackground(bg);

        hudView.setText("GENERATIVE CINEMA // TWO-AXIS ENGINE
Connecting to " + sceneJsonUrl + " ...");

        FrameLayout.LayoutParams params = new FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.WRAP_CONTENT,
            ViewGroup.LayoutParams.WRAP_CONTENT
        );
        params.gravity = Gravity.TOP | Gravity.END;
        params.setMargins(36, 36, 36, 36);
        container.addView(hudView, params);
    }

    public void toggleVisibility() {
        if (hudView == null) return;
        mainHandler.post(() -> {
            int next = (hudView.getVisibility() == View.VISIBLE) ? View.GONE : View.VISIBLE;
            hudView.setVisibility(next);
        });
    }

    public void startPolling(final long intervalMs) {
        if (polling) return;
        polling = true;
        executor.execute(() -> {
            while (polling) {
                fetchAndRender();
                try {
                    Thread.sleep(intervalMs);
                } catch (InterruptedException ignored) {
                    Thread.currentThread().interrupt();
                    break;
                }
            }
        });
    }

    public void stopPolling() {
        polling = false;
        executor.shutdownNow();
    }

    private void fetchAndRender() {
        HttpURLConnection conn = null;
        try {
            URL url = new URL(sceneJsonUrl);
            conn = (HttpURLConnection) url.openConnection();
            conn.setRequestMethod("GET");
            conn.setConnectTimeout(1500);
            conn.setReadTimeout(1500);

            if (conn.getResponseCode() == 200) {
                BufferedReader reader = new BufferedReader(new InputStreamReader(conn.getInputStream()));
                StringBuilder sb = new StringBuilder();
                String line;
                while ((line = reader.readLine()) != null) {
                    sb.append(line);
                }
                reader.close();
                final String formatted = formatMetadata(new JSONObject(sb.toString()));
                mainHandler.post(() -> {
                    if (hudView != null) {
                        hudView.setText(formatted);
                    }
                });
            }
        } catch (Exception ignored) {
        } finally {
            if (conn != null) conn.disconnect();
        }
    }

    public static String formatMetadata(JSONObject root) {
        try {
            String sceneId = root.optString("scene_id", "gcc_live");
            JSONObject stream = root.optJSONObject("stream");
            String audio = (stream != null) ? stream.optString("audio_channels", "9.1") : "9.1";

            JSONObject matrix = root.getJSONObject("narrative_matrix");
            JSONObject axis1 = matrix.getJSONObject("axis_1_conflict");
            JSONObject axis2 = matrix.getJSONObject("axis_2_world_logic");

            String archetype = axis1.optString("archetype", "UNKNOWN");
            String outcome = axis1.optString("terminal_outcome", "UNRESOLVED");
            boolean guardrails = axis1.optBoolean("legacy_moral_guardrails", false);

            JSONObject p = axis1.getJSONObject("protagonist_ocean");
            JSONObject a = axis1.getJSONObject("antagonist_ocean");

            double lambda = axis2.optDouble("illogicality_index", 0.0);
            String regime = axis2.optString("regime", "HARD_REALISM");
            String hash = axis2.optString("world_logic_hash", "0x0");

            return String.format(
                Locale.US,
                "GENERATIVE CINEMA // TWO-AXIS HUD
" +
                "Scene: %s  |  Audio: %s Surround
" +
                "Archetype: %s
" +
                "Outcome: %s (Guardrails: %s)
" +
                "Lambda (World Logic): %.2f [%s]  Hash: %s
" +
                "Protag OCEAN: O:%.2f C:%.2f E:%.2f A:%.2f N:%.2f
" +
                "Antag  OCEAN: O:%.2f C:%.2f E:%.2f A:%.2f N:%.2f",
                sceneId, audio,
                archetype,
                outcome, guardrails ? "ON" : "OFF",
                lambda, regime, hash,
                p.optDouble("openness"), p.optDouble("conscientiousness"),
                p.optDouble("extraversion"), p.optDouble("agreeableness"), p.optDouble("neuroticism"),
                a.optDouble("openness"), a.optDouble("conscientiousness"),
                a.optDouble("extraversion"), a.optDouble("agreeableness"), a.optDouble("neuroticism")
            );
        } catch (Exception e) {
            return "GENERATIVE CINEMA // Parsing scene.json...";
        }
    }
}
