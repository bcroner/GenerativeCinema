#include "BriansCinemaAssetLoader.hpp"
#include <cassert>
#include <cmath>
#include <iostream>

int main() {
    using namespace brians_engine::cinema;

    const char* sample_json =
        R"({"act":3,"tension":0.88,"stability":0.35,"environment_mesh":"env_orbital_station_deck.glb","lighting_lut":"lut_cold_tungsten_hdr10.cube","weather_profile":"torrential_rain_physx","protagonist_wardrobe":"trenchcoat_weathered","audio_gain_left":0.42,"audio_gain_right":0.18})";

    CuratedCinemaScene scene;
    assert(BriansCinemaAssetLoader::parse_scene_json(sample_json, scene));
    assert(scene.act == 3);
    assert(scene.environment_mesh == "env_orbital_station_deck.glb");
    assert(scene.lighting_lut == "lut_cold_tungsten_hdr10.cube");
    assert(scene.weather_profile == "torrential_rain_physx");
    assert(scene.protagonist_wardrobe == "trenchcoat_weathered");
    assert(std::fabs(scene.audio_gain_left - 0.42f) < 0.001f);

    std::cout << "[PASS] BriansCinemaAssetLoader: Zero-dependency /scene.json parser verified.\n";
    return 0;
}
