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
from arc_permuter import build_big_arch_permutation
from cast_registry import generate_ensemble_cast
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
    arc_seed: int | None = None,
    forbid_hero_win: bool = True,
    cast_size: int = 5,
) -> Dict[str, Any]:
    engine = TwoAxisNarrativeEngine(legacy_moral_guardrails=False)
    matrix_state = engine.generate_three_act_plan(
        protagonist=protagonist,
        antagonist=antagonist,
        illogicality_index=illogicality_index,
        axioms=axioms,
        forced_outcome=forced_outcome,
    )

    arch_perm = build_big_arch_permutation(
        protag_ocean=matrix_state.axis_1_conflict["protagonist_ocean"],
        antag_ocean=matrix_state.axis_1_conflict["antagonist_ocean"],
        seed=arc_seed,
        forbid_hero_win=forbid_hero_win,
    )
    matrix_dict = asdict(matrix_state)
    matrix_dict["big_arch_permutation"] = asdict(arch_perm)
    cast_roster = generate_ensemble_cast(
        protag_ocean=matrix_state.axis_1_conflict["protagonist_ocean"],
        antag_ocean=matrix_state.axis_1_conflict["antagonist_ocean"],
        arch_perm=matrix_dict["big_arch_permutation"],
        cast_size=cast_size,
        seed=arc_seed,
    )
    matrix_dict["cast_roster"] = cast_roster
    matrix_dict["three_act_beats"][0]["summary"] = arch_perm.act_1_directive
    matrix_dict["three_act_beats"][1]["summary"] = arch_perm.act_2_directive
    matrix_dict["three_act_beats"][2]["summary"] = arch_perm.act_3_directive

    return {
        "schema_version": "2.0.0-two-axis",
        "scene_id": scene_id,
        "timestamp_utc": int(time.time()),
        "stream": {
            "hls_manifest": hls_manifest_url,
            "audio_channels": "9.1",
            "gcc_interactive_ready": True,
        },
        "narrative_matrix": matrix_dict,
        "engine_directives": {
            "allow_lethal_npc_resolution": True,
            "protagonist_survives": arch_perm.protagonist_survives,
            "conflict_overcome": arch_perm.conflict_overcome,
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
