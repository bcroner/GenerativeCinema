# GenerativeCinema

**Dynamic 3SAT Narrative Consistency Engine, 9.1 Spatial Audio Renderer & Live HLS Streaming Server**

`GenerativeCinema` generates real-time, logically consistent streaming cinema manifests on local hardware—eliminating heavy cloud rendering costs by pairing a C++20 DPLL 3SAT narrative solver and 9.1-channel spatial audio renderer with a lightweight Android / Fire TV endpoint player (`PlaybackEngine.java`).

---

## System Architecture

### 1. The C++20 Server Pipeline (`server/`)
* **Narrative Consistency Bridge (`server/include/solver_bridge.hpp`):** Translates plot milestones and character constraints into propositional logic clauses solved via a fast DPLL 3SAT engine to guarantee contradiction-free world states.
* **Asset Curator (`server/include/asset_curator.hpp`):** Maps verified truth assignments onto 3D environment meshes, HDR10 lighting LUTs, weather profiles, and character wardrobe states.
* **Geometry Audio Renderer (`server/include/audio_renderer.hpp`):** Synthesizes 9.1-channel spatial audio bed gains (`L, R, C, LFE, Ls, Rs, Lrs, Rrs, Lw, Rw`) from 3D virtual coordinates.
* **Live HLS Streaming Server (`server/src/main.cpp`):** Serves dynamically updating `.m3u8` HLS playlists over HTTP (`--serve 8080`) with incrementing `#EXT-X-MEDIA-SEQUENCE` and real-time spatial audio panning.

### 2. The Lightweight Client Player (`client/android/`)
* **Playback Engine (`client/android/app/src/main/java/com/gc/player/PlaybackEngine.java`):** Lightweight Android / Amazon Fire TV client that fetches live `.m3u8` manifests and passes raw spatial audio bitstreams directly over HDMI.

---

## Build, Test & Live HLS Streaming

```bash
# 1. Build the C++20 server & run self-test
mkdir -p build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
cmake --build . -j
./generative_cinema_server --self-test

# 2. Start the live HTTP HLS streaming server on port 8080
./generative_cinema_server --serve 8080
```

In a second terminal, fetch live streaming manifests from the server:

```bash
curl -i http://localhost:8080/stream.m3u8
```

### Compiling the Android Client (`PlaybackEngine.java`)

```bash
mkdir -p build/java_classes
javac -d build/java_classes client/android/app/src/main/java/com/gc/player/PlaybackEngine.java
```

---

## License

Licensed under the **AGPL-3.0 License** — see `LICENSE` for details.
