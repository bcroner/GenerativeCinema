#pragma once

#include <cctype>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace bge::cinema {

struct OceanProfile {
    float openness = 0.5f;
    float conscientiousness = 0.5f;
    float extraversion = 0.5f;
    float agreeableness = 0.5f;
    float neuroticism = 0.5f;
};

struct ThreeActBeat {
    int act = 1;
    std::string beat;
    std::string summary;
};

struct NarrativeMatrixData {
    std::string archetype;
    std::string terminal_outcome;
    std::string tactical_dynamic;
    bool legacy_moral_guardrails = false;

    OceanProfile protagonist_ocean;
    OceanProfile antagonist_ocean;

    float illogicality_index = 0.0f;
    std::string regime;
    std::string world_logic_hash;
    std::vector<std::string> propagated_constraints;
    std::vector<ThreeActBeat> three_act_beats;
};

struct EngineDirectives {
    bool allow_lethal_npc_resolution = true;
    std::string enforce_world_logic_hash;
};

struct CinemaSceneAsset {
    std::string schema_version;
    std::string scene_id;
    std::string hls_manifest;
    std::string audio_channels;
    bool gcc_interactive_ready = false;

    NarrativeMatrixData narrative_matrix;
    EngineDirectives engine_directives;
};

class BriansCinemaAssetLoader {
public:
    static CinemaSceneAsset LoadFromFile(const std::string& filepath) {
        std::ifstream file(filepath);
        if (!file.is_open()) {
            throw std::runtime_error("Failed to open scene.json: " + filepath);
        }
        std::stringstream buffer;
        buffer << file.rdbuf();
        return ParseFromString(buffer.str());
    }

    static CinemaSceneAsset ParseFromString(const std::string& json) {
        CinemaSceneAsset asset;
        asset.schema_version = ExtractString(json, "schema_version");
        asset.scene_id = ExtractString(json, "scene_id");
        asset.hls_manifest = ExtractString(json, "hls_manifest");
        asset.audio_channels = ExtractString(json, "audio_channels");
        asset.gcc_interactive_ready = ExtractBool(json, "gcc_interactive_ready", false);

        std::string matrix_obj = ExtractObject(json, "narrative_matrix");
        std::string axis1_obj = ExtractObject(matrix_obj, "axis_1_conflict");
        asset.narrative_matrix.archetype = ExtractString(axis1_obj, "archetype");
        asset.narrative_matrix.terminal_outcome = ExtractString(axis1_obj, "terminal_outcome");
        asset.narrative_matrix.tactical_dynamic = ExtractString(axis1_obj, "tactical_dynamic");
        asset.narrative_matrix.legacy_moral_guardrails =
            ExtractBool(axis1_obj, "legacy_moral_guardrails", false);

        asset.narrative_matrix.protagonist_ocean =
            ParseOcean(ExtractObject(axis1_obj, "protagonist_ocean"));
        asset.narrative_matrix.antagonist_ocean =
            ParseOcean(ExtractObject(axis1_obj, "antagonist_ocean"));

        std::string axis2_obj = ExtractObject(matrix_obj, "axis_2_world_logic");
        asset.narrative_matrix.illogicality_index =
            ExtractFloat(axis2_obj, "illogicality_index", 0.0f);
        asset.narrative_matrix.regime = ExtractString(axis2_obj, "regime");
        asset.narrative_matrix.world_logic_hash = ExtractString(axis2_obj, "world_logic_hash");
        asset.narrative_matrix.propagated_constraints =
            ExtractStringArray(axis2_obj, "propagated_constraints");

        asset.narrative_matrix.three_act_beats =
            ParseBeats(ExtractArray(matrix_obj, "three_act_beats"));

        std::string directives_obj = ExtractObject(json, "engine_directives");
        asset.engine_directives.allow_lethal_npc_resolution =
            ExtractBool(directives_obj, "allow_lethal_npc_resolution", true);
        asset.engine_directives.enforce_world_logic_hash =
            ExtractString(directives_obj, "enforce_world_logic_hash");

        return asset;
    }

private:
    static size_t FindKeyColon(const std::string& src, const std::string& key, size_t start = 0) {
        std::string token = "\"" + key + "\"";
        size_t pos = src.find(token, start);
        while (pos != std::string::npos) {
            size_t colon = pos + token.size();
            while (colon < src.size() && std::isspace(static_cast<unsigned char>(src[colon]))) {
                ++colon;
            }
            if (colon < src.size() && src[colon] == ':') {
                return colon;
            }
            pos = src.find(token, pos + token.size());
        }
        return std::string::npos;
    }

    static size_t SkipWhitespace(const std::string& src, size_t pos) {
        while (pos < src.size() && std::isspace(static_cast<unsigned char>(src[pos]))) {
            ++pos;
        }
        return pos;
    }

    static std::string ExtractString(const std::string& src, const std::string& key) {
        size_t colon = FindKeyColon(src, key);
        if (colon == std::string::npos) return "";
        size_t pos = SkipWhitespace(src, colon + 1);
        if (pos >= src.size() || src[pos] != '"') return "";
        ++pos;
        std::string out;
        while (pos < src.size()) {
            if (src[pos] == '\\' && pos + 1 < src.size()) {
                out += src[pos + 1];
                pos += 2;
            } else if (src[pos] == '"') {
                break;
            } else {
                out += src[pos++];
            }
        }
        return out;
    }

    static float ExtractFloat(const std::string& src, const std::string& key, float fallback) {
        size_t colon = FindKeyColon(src, key);
        if (colon == std::string::npos) return fallback;
        size_t pos = SkipWhitespace(src, colon + 1);
        if (pos >= src.size()) return fallback;
        char* endPtr = nullptr;
        float val = std::strtof(src.c_str() + pos, &endPtr);
        return (endPtr != src.c_str() + pos) ? val : fallback;
    }

    static int ExtractInt(const std::string& src, const std::string& key, int fallback) {
        return static_cast<int>(ExtractFloat(src, key, static_cast<float>(fallback)));
    }

    static bool ExtractBool(const std::string& src, const std::string& key, bool fallback) {
        size_t colon = FindKeyColon(src, key);
        if (colon == std::string::npos) return fallback;
        size_t pos = SkipWhitespace(src, colon + 1);
        if (src.compare(pos, 4, "true") == 0) return true;
        if (src.compare(pos, 5, "false") == 0) return false;
        return fallback;
    }

    static std::string ExtractBalancedBlock(const std::string& src, size_t openPos, char openCh, char closeCh) {
        if (openPos >= src.size() || src[openPos] != openCh) return "";
        int depth = 0;
        bool inStr = false;
        for (size_t i = openPos; i < src.size(); ++i) {
            char c = src[i];
            if (c == '"' && (i == 0 || src[i - 1] != '\\')) {
                inStr = !inStr;
            } else if (!inStr) {
                if (c == openCh) ++depth;
                else if (c == closeCh) {
                    --depth;
                    if (depth == 0) {
                        return src.substr(openPos, i - openPos + 1);
                    }
                }
            }
        }
        return "";
    }

    static std::string ExtractObject(const std::string& src, const std::string& key) {
        size_t colon = FindKeyColon(src, key);
        if (colon == std::string::npos) return "";
        size_t pos = SkipWhitespace(src, colon + 1);
        return ExtractBalancedBlock(src, pos, '{', '}');
    }

    static std::string ExtractArray(const std::string& src, const std::string& key) {
        size_t colon = FindKeyColon(src, key);
        if (colon == std::string::npos) return "";
        size_t pos = SkipWhitespace(src, colon + 1);
        return ExtractBalancedBlock(src, pos, '[', ']');
    }

    static std::vector<std::string> ExtractStringArray(const std::string& src, const std::string& key) {
        std::vector<std::string> result;
        std::string arr = ExtractArray(src, key);
        if (arr.size() < 2) return result;
        size_t pos = 1;
        while (pos < arr.size() - 1) {
            pos = SkipWhitespace(arr, pos);
            if (arr[pos] == '"') {
                ++pos;
                std::string item;
                while (pos < arr.size()) {
                    if (arr[pos] == '\\' && pos + 1 < arr.size()) {
                        item += arr[pos + 1];
                        pos += 2;
                    } else if (arr[pos] == '"') {
                        ++pos;
                        break;
                    } else {
                        item += arr[pos++];
                    }
                }
                result.push_back(item);
            } else {
                ++pos;
            }
        }
        return result;
    }

    static OceanProfile ParseOcean(const std::string& obj) {
        OceanProfile p;
        p.openness = ExtractFloat(obj, "openness", 0.5f);
        p.conscientiousness = ExtractFloat(obj, "conscientiousness", 0.5f);
        p.extraversion = ExtractFloat(obj, "extraversion", 0.5f);
        p.agreeableness = ExtractFloat(obj, "agreeableness", 0.5f);
        p.neuroticism = ExtractFloat(obj, "neuroticism", 0.5f);
        return p;
    }

    static std::vector<ThreeActBeat> ParseBeats(const std::string& arr) {
        std::vector<ThreeActBeat> beats;
        if (arr.size() < 2) return beats;
        size_t pos = 1;
        while (pos < arr.size() - 1) {
            pos = SkipWhitespace(arr, pos);
            if (arr[pos] == '{') {
                std::string obj = ExtractBalancedBlock(arr, pos, '{', '}');
                if (obj.empty()) break;
                ThreeActBeat b;
                b.act = ExtractInt(obj, "act", 1);
                b.beat = ExtractString(obj, "beat");
                b.summary = ExtractString(obj, "summary");
                beats.push_back(b);
                pos += obj.size();
            } else {
                ++pos;
            }
        }
        return beats;
    }
};

} // namespace bge::cinema
