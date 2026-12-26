#pragma once
#include <array>
#include <cmath>
#include <cstdint>

namespace gc::server {

struct Vec3 {
    float x;
    float y;
    float z;
};

// 9.1 Channel Spatial Audio Bed (L, R, C, LFE, Ls, Rs, Lrs, Rrs, Lw, Rw)
struct SpatialFrame9_1 {
    std::array<float, 10> channel_gains;
};

class GeometryAudioRenderer {
public:
    [[nodiscard]] static SpatialFrame9_1 render_source(Vec3 listener, Vec3 source) noexcept {
        float dx = source.x - listener.x;
        float dy = source.y - listener.y;
        float dz = source.z - listener.z;
        float dist = std::sqrt(dx * dx + dy * dy + dz * dz);
        float atten = 1.0f / (1.0f + 0.15f * dist);

        float pan_x = (dist > 1e-4f) ? (dx / dist) : 0.0f; // -1 left .. +1 right
        float pan_z = (dist > 1e-4f) ? (dz / dist) : 1.0f; // +1 front .. -1 rear

        float left_weight  = 0.5f * (1.0f - pan_x) * atten;
        float right_weight = 0.5f * (1.0f + pan_x) * atten;
        float front_weight = 0.5f * (1.0f + pan_z);
        float rear_weight  = 0.5f * (1.0f - pan_z);

        SpatialFrame9_1 frame{};
        frame.channel_gains[0] = left_weight * front_weight;          // L
        frame.channel_gains[1] = right_weight * front_weight;         // R
        frame.channel_gains[2] = (1.0f - std::abs(pan_x)) * atten;    // C
        frame.channel_gains[3] = 0.35f * atten;                       // LFE
        frame.channel_gains[4] = left_weight * 0.5f;                  // Ls
        frame.channel_gains[5] = right_weight * 0.5f;                 // Rs
        frame.channel_gains[6] = left_weight * rear_weight;           // Lrs
        frame.channel_gains[7] = right_weight * rear_weight;          // Rrs
        frame.channel_gains[8] = left_weight * (dy > 0 ? 0.6f : 0.1f);  // Lw (Height)
        frame.channel_gains[9] = right_weight * (dy > 0 ? 0.6f : 0.1f); // Rw (Height)
        return frame;
    }
};

} // namespace gc::server
