#include "asset_curator.hpp"
#include "audio_renderer.hpp"
#include "solver_bridge.hpp"
#include <arpa/inet.h>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <netinet/in.h>
#include <sstream>
#include <string>
#include <string_view>
#include <sys/socket.h>
#include <unistd.h>

using namespace gc::server;

namespace {

std::string build_hls_manifest(uint64_t media_seq, const SceneAssetBundle& assets, const SpatialFrame9_1& audio) {
    std::ostringstream m3u8;
    m3u8 << "#EXTM3U\n"
         << "#EXT-X-VERSION:7\n"
         << "#EXT-X-TARGETDURATION:4\n"
         << "#EXT-X-MEDIA-SEQUENCE:" << media_seq << "\n"
         << "#EXT-X-GC-ENV-MESH:" << assets.environment_mesh << "\n"
         << "#EXT-X-GC-LIGHTING-LUT:" << assets.lighting_lut << "\n"
         << "#EXT-X-GC-WEATHER:" << assets.weather_profile << "\n"
         << "#EXT-X-GC-AUDIO-9CH-GAIN-L:" << audio.channel_gains[0] << "\n"
         << "#EXT-X-GC-AUDIO-9CH-GAIN-R:" << audio.channel_gains[1] << "\n"
         << "#EXTINF:4.000,\n"
         << "segment_" << media_seq << "_4k_hdr10_9ch.ts\n"
         << "#EXT-X-ENDLIST\n";
    return m3u8.str();
}

void run_http_hls_server(uint16_t port, const SceneAssetBundle& assets) {
    int server_fd = ::socket(AF_INET, SOCK_STREAM, 0);
    if (server_fd < 0) {
        throw std::runtime_error("Failed to create socket");
    }

    int opt = 1;
    ::setsockopt(server_fd, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt));

    sockaddr_in addr{};
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = htonl(INADDR_ANY);
    addr.sin_port = htons(port);

    if (::bind(server_fd, reinterpret_cast<sockaddr*>(&addr), sizeof(addr)) < 0) {
        ::close(server_fd);
        throw std::runtime_error("Failed to bind port " + std::to_string(port));
    }
    if (::listen(server_fd, 16) < 0) {
        ::close(server_fd);
        throw std::runtime_error("Failed to listen on port " + std::to_string(port));
    }

    std::cout << "[HLS] GenerativeCinema live server streaming at http://0.0.0:" << port << "/stream.m3u8\n";

    uint64_t seq = 1;
    while (true) {
        int client_fd = ::accept(server_fd, nullptr, nullptr);
        if (client_fd < 0) continue;

        char req_buf[1024]{};
        (void)::recv(client_fd, req_buf, sizeof(req_buf) - 1, 0);

        // Orbit virtual 3D audio source smoothly across frames
        float angle = static_cast<float>(seq) * 0.35f;
        SpatialFrame9_1 audio = GeometryAudioRenderer::render_source(
            {0.0f, 0.0f, 0.0f},
            {std::sin(angle) * 3.0f, 1.2f, std::cos(angle) * 3.0f}
        );

        std::string body = build_hls_manifest(seq++, assets, audio);
        std::ostringstream resp;
        resp << "HTTP/1.1 200 OK\r\n"
             << "Content-Type: application/vnd.apple.mpegurl\r\n"
             << "Access-Control-Allow-Origin: *\r\n"
             << "Content-Length: " << body.size() << "\r\n"
             << "Connection: close\r\n\r\n"
             << body;

        std::string raw_resp = resp.str();
        (void)::send(client_fd, raw_resp.data(), raw_resp.size(), 0);
        ::close(client_fd);
    }
}

} // namespace

int main(int argc, char** argv) {
    NarrativeSatSolver solver(3);
    solver.add_clause(1, 2, 3);
    solver.add_clause(-1, 2, 2);
    solver.add_clause(1, 1, 1);

    auto sat_result = solver.solve();
    assert(sat_result.has_value());
    const auto& truth = *sat_result;
    assert(truth[1] == 1 && truth[2] == 1);

    NarrativeSatSolver bad_solver(1);
    bad_solver.add_clause(1, 1, 1);
    bad_solver.add_clause(-1, -1, -1);
    assert(!bad_solver.solve().has_value());

    SceneAssetBundle assets = AssetCurator::curate_from_assignment(truth);
    SpatialFrame9_1 audio = GeometryAudioRenderer::render_source({0.0f, 0.0f, 0.0f}, {-2.0f, 1.5f, 3.0f});
    assert(audio.channel_gains[0] > audio.channel_gains[1]);

    if (argc >= 3 && std::string_view(argv[1]) == "--serve") {
        uint16_t port = static_cast<uint16_t>(std::stoi(argv[2]));
        run_http_hls_server(port, assets);
        return 0;
    }

    std::string manifest = build_hls_manifest(1, assets, audio);
    assert(manifest.find("#EXTM3U") != std::string::npos);

    if (argc > 1 && std::string_view(argv[1]) == "--self-test") {
        std::cout << "[PASS] generative_cinema_server: 3SAT solver, AssetCurator, 9.1 spatial audio, and HLS manifest verified.\n";
    } else {
        std::cout << manifest;
    }
    return 0;
}
