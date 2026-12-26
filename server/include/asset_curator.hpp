#pragma once
#include <string>
#include <vector>

namespace gc::server {

struct SceneAssetBundle {
    std::string environment_mesh;
    std::string lighting_lut;
    std::string weather_profile;
    std::string protagonist_wardrobe;
};

// Maps verified 3SAT narrative assignments into 3D scene assets
class AssetCurator {
public:
    [[nodiscard]] static SceneAssetBundle curate_from_assignment(const std::vector<int>& truth) {
        SceneAssetBundle bundle{
            .environment_mesh     = "env_cyber_harbor_night.glb",
            .lighting_lut         = "lut_neon_noir_hdr10.cube",
            .weather_profile      = "clear_mist",
            .protagonist_wardrobe = "trenchcoat_clean"
        };

        if (truth.size() > 1 && truth[1] == 1) {
            bundle.environment_mesh = "env_orbital_station_deck.glb";
            bundle.lighting_lut     = "lut_cold_tungsten_hdr10.cube";
        }
        if (truth.size() > 2 && truth[2] == 1) {
            bundle.weather_profile = "torrential_rain_physx";
        }
        if (truth.size() > 3 && truth[3] == 1) {
            bundle.protagonist_wardrobe = "trenchcoat_weathered";
        }
        return bundle;
    }
};

} // namespace gc::server
