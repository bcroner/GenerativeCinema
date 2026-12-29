#!/usr/bin/env python3
"""
Generative Cinema - GET /scene.json Payload Builder
Bridges TwoAxisNarrativeEngine state into BriansGameEngine & HLS stream metadata.
"""

from __future__ import annotations
from dataclasses import asdict
import json
import time
from typing import Dict, Any
from narrative_matrix import (
    TwoAxisNarrativeEngine,
    OceanVector,
    WorldAxiom,
    TerminalOutcome,
)


def build_scene_payload(
    scene_id: str,
    protagonist: OceanVector,
    antagonist: OceanVector,
    illogicality_index: float,
    axioms: list[WorldAxiom],
    forced_outcome: TerminalOutcome | None = None,
    hls_manifest_url: str = "http://localhost:8080/live/stream.m3u8",
) -> Dict[str, Any]:
    engine = TwoAxisNarrativeEngine(legacy_moral_guardrails=False)
    matrix_state = engine.generate_three_act_plan(
        protagonist=protagonist,
        antagonist=antagonist,
        illogicality_index=illogicality_index,
        axioms=axioms,
        forced_outcome=forced_outcome,
    )

    return {
        "schema_version": "2.0.0-two-axis",
        "scene_id": scene_id,
        "timestamp_utc": int(time.time()),
        "stream": {
            "hls_manifest": hls_manifest_url,
            "audio_channels": "9.1",
            "gcc_interactive_ready": True,
        },
        "narrative_matrix": asdict(matrix_state),
        "engine_directives": {
            "allow_lethal_npc_resolution": True,
            "enforce_world_logic_hash": matrix_state.world_logic_hash,
            "npc_ai_profiles": [
                {
                    "role": "protagonist",
                    "ocean": matrix_state.axis_1_conflict["protagonist_ocean"],
                },
                {
                    "role": "antagonist",
                    "ocean": matrix_state.axis_1_conflict["antagonist_ocean"],
                },
            ],
        },
    }


if __name__ == "__main__":
    # Scenario 2: Low-Agreeableness Protagonist defeats High-Agreeableness Hero -> Evil Wins
    evil_protag = OceanVector(openness=0.75, conscientiousness=0.85, extraversion=0.80, agreeableness=0.04, neuroticism=0.15)
    agreeable_hero = OceanVector(openness=0.60, conscientiousness=0.80, extraversion=0.65, agreeableness=0.92, neuroticism=0.40)

    payload = build_scene_payload(
        scene_id="gcc_dominion_001",
        protagonist=evil_protag,
        antagonist=agreeable_hero,
        illogicality_index=0.0,
        axioms=[],
        forced_outcome=TerminalOutcome.TOTAL_SUBJUGATION_EVIL_WINS,
    )

    with open("scene.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    print("Generated scene.json successfully:")
    print(json.dumps(payload, indent=2))
