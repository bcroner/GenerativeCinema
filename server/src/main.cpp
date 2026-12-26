#include "asset_curator.hpp"
#include "audio_renderer.hpp"
#include "solver_bridge.hpp"
#include <cassert>
#include <iostream>
#include <sstream>
#include <string>
#include <string_view>

using namespace gc::server;

namespace {

std::string build_hls_manifest(const SceneAssetBundle& assets, const SpatialFrame9_1& audio) {
    std::ostringstream m3u8;
    m3u8 << "#EXTM3U\n"
         << "#EXT-X-VERSION:7\n"
         << "#EXT-X-TARGETDURATION:4\n"
         << "#EXT-X-MEDIA-SEQUENCE:1\n"
         << "#EXT-X-GC-ENV-MESH:" << assets.environment_mesh << "\n"
         << "#EXT-X-GC-LIGHTING-LUT:" << assets.lighting_lut << "\n"
         << "#EXT-X-GC-WEATHER:" << assets.weather_profile << "\n"
         << "#EXT-X-GC-AUDIO-9CH-GAIN-L:" << audio.channel_gains[0] << "\n"
         << "#EXTINF:4.000,\n"
         << "segment_0001_4k_hdr10_9ch.ts\n"
         << "#EXT-X-ENDLIST\n";
    return m3u8.str();
}

} // namespace

int main(int argc, char** argv) {
    // 1. Solve 3-variable narrative consistency constraints via DPLL 3SAT
    // Vars: 1=OrbitalStation, 2=TorrentialRain, 3=WeatheredWardrobe
    NarrativeSatSolver solver(3);
    solver.add_clause(1, 2, 3);    // At least one dramatic element active
    solver.add_clause(-1, 2, 2);   // If OrbitalStation(1), then TorrentialRain(2)
    solver.add_clause(1, 1, 1);    // Force OrbitalStation(1) = true

    auto sat_result = solver.solve();
    assert(sat_result.has_value());
    const auto& truth = *sat_result;
    assert(truth[1] == 1 && truth[2] == 1);

    // Verify unsatisfiable contradiction returns std::nullopt
    NarrativeSatSolver bad_solver(1);
    bad_solver.add_clause(1, 1, 1);
    bad_solver.add_clause(-1, -1, -1);
    assert(!bad_solver.solve().has_value());

    // 2. Curate 3D scene assets & synthesize 9.1 spatial audio frame
    SceneAssetBundle assets = AssetCurator::curate_from_assignment(truth);
    assert(assets.environment_mesh == "env_orbital_station_deck.glb");
    assert(assets.weather_profile == "torrential_rain_physx");

    SpatialFrame9_1 audio = GeometryAudioRenderer::render_source({0.0f, 0.0f, 0.0f}, {-2.0f, 1.5f, 3.0f});
    assert(audio.channel_gains[0] > audio.channel_gains[1]); // Left speaker louder than right

    // 3. Compile HLS manifest
    std::string manifest = build_hls_manifest(assets, audio);
    assert(manifest.find("#EXTM3U") != std::string::npos);
    assert(manifest.find("env_orbital_station_deck.glb") != std::string::npos);

    if (argc > 1 && std::string_view(argv[1]) == "--self-test") {
        std::cout << "[PASS] generative_cinema_server: 3SAT solver, AssetCurator, 9.1 spatial audio, and HLS manifest verified.\n";
    } else {
        std::cout << manifest;
    }
    return 0;
}
