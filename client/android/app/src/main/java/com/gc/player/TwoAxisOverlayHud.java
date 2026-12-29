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
import android.view.KeyEvent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import org.json.JSONObject;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class TwoAxisOverlayHud {
    private static final String[] PRESETS = {
        "chaos_vs_malice",
        "dominion_of_evil",
        "detached_erasure",
        "scorched_earth"
    };

    private final Context context;
    private final String baseUrl;
    private final String sceneJsonUrl;
    private final String regenerateUrl;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());
    private final ExecutorService executor = Executors.newSingleThreadExecutor();

    private LinearLayout rootCard;
    private TextView hudView;
    private TextView menuView;
    private volatile boolean polling = false;

    private boolean menuExpanded = false;
    private int focusedRow = 0;
    private int selectedPresetIdx = 0;
    private double selectedLambda = 0.35;
    private String statusBanner = "Press MENU/INFO for D-Pad Director";

    public TwoAxisOverlayHud(Context context, String serverBaseUrl) {
        this.context = context;
        this.baseUrl = serverBaseUrl.endsWith("/")
            ? serverBaseUrl.substring(0, serverBaseUrl.length() - 1)
            : serverBaseUrl;
        this.sceneJsonUrl = this.baseUrl + "/scene.json";
        this.regenerateUrl = this.baseUrl + "/narrative/regenerate";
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
        if (container == null || rootCard != null) return;

        rootCard = new LinearLayout(context);
        rootCard.setOrientation(LinearLayout.VERTICAL);
        rootCard.setPadding(28, 20, 28, 20);

        GradientDrawable bg = new GradientDrawable();
        bg.setColor(Color.argb(215, 14, 20, 30));
        bg.setCornerRadius(14f);
        bg.setStroke(2, Color.argb(220, 72, 210, 145));
        rootCard.setBackground(bg);

        hudView = new TextView(context);
        hudView.setTextColor(Color.WHITE);
        hudView.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        hudView.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        hudView.setLineSpacing(5f, 1.0f);
        hudView.setText("GENERATIVE CINEMA // TWO-AXIS LIVE\nConnecting to " + sceneJsonUrl + " ...");

        menuView = new TextView(context);
        menuView.setTextColor(Color.rgb(115, 240, 175));
        menuView.setTypeface(Typeface.MONOSPACE, Typeface.BOLD);
        menuView.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        menuView.setPadding(0, 14, 0, 0);
        menuView.setLineSpacing(5f, 1.0f);
        refreshMenuText();

        rootCard.addView(hudView);
        rootCard.addView(menuView);

        FrameLayout.LayoutParams params = new FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.WRAP_CONTENT,
            ViewGroup.LayoutParams.WRAP_CONTENT
        );
        params.gravity = Gravity.TOP | Gravity.END;
        params.setMargins(36, 36, 36, 36);
        container.addView(rootCard, params);
    }

    public void toggleMenu() {
        menuExpanded = !menuExpanded;
        mainHandler.post(this::refreshMenuText);
    }

    public void toggleVisibility() {
        if (rootCard == null) return;
        mainHandler.post(() -> {
            int next = (rootCard.getVisibility() == View.VISIBLE) ? View.GONE : View.VISIBLE;
            rootCard.setVisibility(next);
        });
    }

    public boolean handleDpadKey(int keyCode) {
        if (keyCode == KeyEvent.KEYCODE_MENU || keyCode == KeyEvent.KEYCODE_INFO) {
            if (rootCard != null && rootCard.getVisibility() != View.VISIBLE) {
                rootCard.setVisibility(View.VISIBLE);
            }
            toggleMenu();
            return true;
        }
        if (!menuExpanded) {
            switch (keyCode) {
                case KeyEvent.KEYCODE_DPAD_UP:
                    postGccInputAsync(0.0f, -1.0f, "MOVE");
                    return true;
                case KeyEvent.KEYCODE_DPAD_DOWN:
                    postGccInputAsync(0.0f, 1.0f, "MOVE");
                    return true;
                case KeyEvent.KEYCODE_DPAD_LEFT:
                    postGccInputAsync(-1.0f, 0.0f, "MOVE");
                    return true;
                case KeyEvent.KEYCODE_DPAD_RIGHT:
                    postGccInputAsync(1.0f, 0.0f, "MOVE");
                    return true;
                case KeyEvent.KEYCODE_DPAD_CENTER:
                case KeyEvent.KEYCODE_ENTER:
                    postGccInputAsync(0.0f, 0.0f, "STRIKE");
                    return true;
                default:
                    return false;
            }
        }

        switch (keyCode) {
            case KeyEvent.KEYCODE_DPAD_UP:
                focusedRow = (focusedRow + 2) % 3;
                mainHandler.post(this::refreshMenuText);
                return true;
            case KeyEvent.KEYCODE_DPAD_DOWN:
                focusedRow = (focusedRow + 1) % 3;
                mainHandler.post(this::refreshMenuText);
                return true;
            case KeyEvent.KEYCODE_DPAD_LEFT:
                if (focusedRow == 0) {
                    selectedPresetIdx = (selectedPresetIdx + PRESETS.length - 1) % PRESETS.length;
                } else if (focusedRow == 1) {
                    selectedLambda = Math.max(0.0, Math.round((selectedLambda - 0.15) * 100.0) / 100.0);
                }
                mainHandler.post(this::refreshMenuText);
                return true;
            case KeyEvent.KEYCODE_DPAD_RIGHT:
                if (focusedRow == 0) {
                    selectedPresetIdx = (selectedPresetIdx + 1) % PRESETS.length;
                } else if (focusedRow == 1) {
                    selectedLambda = Math.min(1.0, Math.round((selectedLambda + 0.15) * 100.0) / 100.0);
                }
                mainHandler.post(this::refreshMenuText);
                return true;
            case KeyEvent.KEYCODE_DPAD_CENTER:
            case KeyEvent.KEYCODE_ENTER:
                triggerRegenerateAsync();
                return true;
            case KeyEvent.KEYCODE_BACK:
                menuExpanded = false;
                mainHandler.post(this::refreshMenuText);
                return true;
            default:
                return false;
        }
    }

    private void refreshMenuText() {
        if (menuView == null) return;
        if (!menuExpanded) {
            menuView.setText("[" + statusBanner + "]");
            return;
        }
        String r0 = (focusedRow == 0 ? "* " : "  ") + "Preset: [ " + PRESETS[selectedPresetIdx].toUpperCase(Locale.US) + " ]";
        String r1 = (focusedRow == 1 ? "* " : "  ") + String.format(Locale.US, "Lambda (World Logic): [ %.2f ]", selectedLambda);
        String r2 = (focusedRow == 2 ? "* " : "  ") + "[ PRESS OK TO REGENERATE LIVE STREAM ]";
        menuView.setText(
            "----------------------------------------\n" +
            "D-PAD TWO-AXIS DIRECTOR (" + statusBanner + ")\n" +
            r0 + "\n" + r1 + "\n" + r2
        );
    }

    private void postGccInputAsync(final float moveX, final float moveZ, final String action) {
        executor.execute(() -> {
            HttpURLConnection conn = null;
            try {
                URL url = new URL(this.baseUrl + "/gcc/input");
                conn = (HttpURLConnection) url.openConnection();
                conn.setRequestMethod("POST");
                conn.setRequestProperty("Content-Type", "application/json");
                conn.setDoOutput(true);
                conn.setConnectTimeout(1000);
                conn.setReadTimeout(1000);
                String body = String.format(
                    Locale.US,
                    "{\"move_x\":%.2f,\"move_z\":%.2f,\"action\":\"%s\",\"target_role\":\"auto\"}",
                    moveX, moveZ, action
                );
                try (OutputStream os = conn.getOutputStream()) {
                    os.write(body.getBytes(StandardCharsets.UTF_8));
                }
                conn.getResponseCode();
            } catch (Exception ignored) {
            } finally {
                if (conn != null) conn.disconnect();
            }
        });
    }

    private void triggerRegenerateAsync() {
        final String preset = PRESETS[selectedPresetIdx];
        final double lam = selectedLambda;
        statusBanner = "Regenerating " + preset + "...";
        mainHandler.post(this::refreshMenuText);

        executor.execute(() -> {
            HttpURLConnection conn = null;
            try {
                URL url = new URL(regenerateUrl);
                conn = (HttpURLConnection) url.openConnection();
                conn.setRequestMethod("POST");
                conn.setRequestProperty("Content-Type", "application/json");
                conn.setDoOutput(true);
                conn.setConnectTimeout(2500);
                conn.setReadTimeout(8000);

                String body = String.format(
                    Locale.US,
                    "{\"scene_id\":\"gcc_tv_%s\",\"preset\":\"%s\",\"lambda\":%.2f}",
                    preset, preset, lam
                );
                try (OutputStream os = conn.getOutputStream()) {
                    os.write(body.getBytes(StandardCharsets.UTF_8));
                }

                int code = conn.getResponseCode();
                statusBanner = (code == 200) ? ("Active: " + preset) : ("HTTP " + code);
                fetchAndRender();
            } catch (Exception e) {
                statusBanner = "Regen offline";
            } finally {
                if (conn != null) conn.disconnect();
                mainHandler.post(this::refreshMenuText);
            }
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
                "GENERATIVE CINEMA // ROLLING 3D HLS\n" +
                "Scene: %s  |  Audio: %s Surround\n" +
                "Archetype: %s\n" +
                "Outcome: %s (Guardrails: %s)\n" +
                "Lambda (World Logic): %.2f [%s]  Hash: %s\n" +
                "Protag OCEAN: O:%.2f C:%.2f E:%.2f A:%.2f N:%.2f\n" +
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
