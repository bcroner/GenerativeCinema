#pragma once
// Drop-in zero-dependency C++20 asset loader for bcroner/BriansGameEngine
// Parses GET http://127.0.0 from bcroner/GenerativeCinema.

#include <cstdio>
#include <cstdlib>
#include <string>
#include <string_view>

namespace brians_engine::cinema {

struct CuratedCinemaScene {
    int         act                  = 1;
    float       tension              = 0.15f;
    float       stability            = 0.65f;
    std::string environment_mesh     = "env_cyber_harbor_night.glb";
    std::string lighting_lut         = "lut_neon_noir_hdr10.cube";
    std::string weather_profile      = "clear_mist";
    std::string protagonist_wardrobe = "trenchcoat_clean";
    float       audio_gain_left      = 0.5f;
    float       audio_gain_right     = 0.5f;
};

class BriansCinemaAssetLoader {
public:
    explicit BriansCinemaAssetLoader(std::string scene_url = "http://127.0.0")
        : url_(std::move(scene_url)) {}

    [[nodiscard]] static bool parse_scene_json(std::string_view json, CuratedCinemaScene& out) {
        if (json.find("\"environment_mesh\"") == std::string_view::npos) return false;
        out.act                  = parse_int(json, "\"act\"", out.act);
        out.tension              = parse_float(json, "\"tension\"", out.tension);
        out.stability            = parse_float(json, "\"stability\"", out.stability);
        out.environment_mesh     = parse_str(json, "\"environment_mesh\"", out.environment_mesh);
        out.lighting_lut         = parse_str(json, "\"lighting_lut\"", out.lighting_lut);
        out.weather_profile      = parse_str(json, "\"weather_profile\"", out.weather_profile);
        out.protagonist_wardrobe = parse_str(json, "\"protagonist_wardrobe\"", out.protagonist_wardrobe);
        out.audio_gain_left      = parse_float(json, "\"audio_gain_left\"", out.audio_gain_left);
        out.audio_gain_right     = parse_float(json, "\"audio_gain_right\"", out.audio_gain_right);
        return true;
    }

    [[nodiscard]] bool fetch_live_scene(CuratedCinemaScene& out) const {
        std::string cmd = "curl -fsS --max-time 1 \"" + url_ + "\" 2>/dev/null";
        FILE* pipe = popen(cmd.c_str(), "r");
        if (!pipe) return false;
        std::string body;
        char buf[512];
        while (std::fgets(buf, sizeof(buf), pipe) != nullptr) body += buf;
        if (pclose(pipe) != 0 || body.empty()) return false;
        return parse_scene_json(body, out);
    }

private:
    static int parse_int(std::string_view j, std::string_view k, int fallback) {
        size_t p = j.find(k);
        if (p == std::string_view::npos) return fallback;
        p = j.find(':', p + k.size());
        return (p == std::string_view::npos) ? fallback : std::atoi(std::string(j.substr(p + 1)).c_str());
    }

    static float parse_float(std::string_view j, std::string_view k, float fallback) {
        size_t p = j.find(k);
        if (p == std::string_view::npos) return fallback;
        p = j.find(':', p + k.size());
        return (p == std::string_view::npos) ? fallback : std::strtof(std::string(j.substr(p + 1)).c_str(), nullptr);
    }

    static std::string parse_str(std::string_view j, std::string_view k, const std::string& fallback) {
        size_t p = j.find(k);
        if (p == std::string_view::npos) return fallback;
        p = j.find(':', p + k.size());
        if (p == std::string_view::npos) return fallback;
        size_t q1 = j.find('"', p + 1);
        if (q1 == std::string_view::npos) return fallback;
        size_t q2 = j.find('"', q1 + 1);
        if (q2 == std::string_view::npos) return fallback;
        return std::string(j.substr(q1 + 1, q2 - q1 - 1));
    }

    std::string url_;
};

} // namespace brians_engine::cinema
