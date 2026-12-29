package com.gc.player;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.URL;

/**
 * Lightweight GenerativeCinema Endpoint Player for Fire TV Cube / Android TV.
 * Fetches dynamically generated HLS manifests and enforces raw HDMI spatial audio passthrough.
 */
public class PlaybackEngine {
    private TwoAxisOverlayHud twoAxisHud;

    private final String serverManifestUrl;
    private boolean hdmiBitstreamPassthrough = true;

    public PlaybackEngine(String serverManifestUrl) {
        this.serverManifestUrl = serverManifestUrl;
    }

    public void setHdmiBitstreamPassthrough(boolean enabled) {
        this.hdmiBitstreamPassthrough = enabled;
    }

    public boolean isHdmiBitstreamPassthroughEnabled() {
        return this.hdmiBitstreamPassthrough;
    }

    public String fetchLiveManifest() throws Exception {
        URL url = new URL(serverManifestUrl);
        HttpURLConnection conn = (HttpURLConnection) url.openConnection();
        conn.setRequestMethod("GET");
        conn.setConnectTimeout(3000);
        conn.setReadTimeout(3000);

        StringBuilder sb = new StringBuilder();
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(conn.getInputStream()))) {
            String line;
            while ((line = reader.readLine()) != null) {
                sb.append(line).append("\n");
            }
        }
        return sb.toString();
    }

    public void attachTwoAxisHud(android.view.ViewGroup container, String serverBaseUrl) {
        if (twoAxisHud == null) {
            twoAxisHud = new TwoAxisOverlayHud(container.getContext(), serverBaseUrl);
        }
        twoAxisHud.attachToContainer(container);
        twoAxisHud.startPolling(1000L);
    }

    public void toggleTwoAxisHud() {
        if (twoAxisHud != null) {
            twoAxisHud.toggleVisibility();
        }
    }

    public void releaseTwoAxisHud() {
        if (twoAxisHud != null) {
            twoAxisHud.stopPolling();
        }
    }

    public boolean onRemoteKeyDown(int keyCode) {
        return twoAxisHud != null && twoAxisHud.handleDpadKey(keyCode);
    }
}
