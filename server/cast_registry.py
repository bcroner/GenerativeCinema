#!/usr/bin/env python3
"""
Generative Cinema - N-Character Cast & Succession Registry
Supports multi-actor ensembles (3 to 12+ characters) with distinct OCEAN profiles,
faction allegiances, and mid-story protagonist handoffs on EARLY_DECAPITATION.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
import random
from typing import Dict, Any, List, Optional

@dataclass
class CastMember:
    character_id: str
    display_name: str
    faction: str          # "VANGUARD", "DOMINION", "SYNDICATE", "UNALIGNED"
    narrative_slot: str   # "protagonist", "antagonist", "lieutenant", "bystander", "wildcard"
    succession_rank: int  # Lower number = higher priority to inherit focal spotlight
    alive: bool
    ocean: Dict[str, float]

def generate_ensemble_cast(
    protag_ocean: Dict[str, float],
    antag_ocean: Dict[str, float],
    arch_perm: Dict[str, Any],
    cast_size: int = 5,
    seed: Optional[int] = None,
) -> Dict[str, Any]:
    rng = random.Random(seed)
    cast_size = max(3, min(16, int(cast_size)))

    roster: List[CastMember] = [
        CastMember(
            character_id="char_protag_01",
            display_name="Primary Protagonist",
            faction="VANGUARD",
            narrative_slot="protagonist",
            succession_rank=1,
            alive=True,
            ocean=dict(protag_ocean),
        ),
        CastMember(
            character_id="char_antag_01",
            display_name="Primary Antagonist",
            faction="DOMINION",
            narrative_slot="antagonist",
            succession_rank=99,
            alive=True,
            ocean=dict(antag_ocean),
        ),
    ]

    templates = [
        ("char_lt_vanguard", "Vanguard Lieutenant", "VANGUARD", "lieutenant", 2),
        ("char_bystander_01", "Caught Bystander", "UNALIGNED", "bystander", 3),
        ("char_wildcard_01", "Syndicate Opportunist", "SYNDICATE", "wildcard", 4),
        ("char_lt_dominion", "Dominion Enforcer", "DOMINION", "lieutenant", 5),
        ("char_bystander_02", "Archivist Witness", "UNALIGNED", "bystander", 6),
        ("char_wildcard_02", "Rogue Defector", "SYNDICATE", "wildcard", 7),
    ]

    for i in range(cast_size - 2):
        cid, name, faction, slot, rank = templates[i % len(templates)]
        if i >= len(templates):
            cid = f"{cid}_{i}"
            name = f"{name} #{i}"
            rank = 10 + i
        ocean = {
            "openness": round(rng.uniform(0.10, 0.95), 2),
            "conscientiousness": round(rng.uniform(0.10, 0.95), 2),
            "extraversion": round(rng.uniform(0.15, 0.95), 2),
            "agreeableness": round(rng.uniform(0.05, 0.90), 2),
            "neuroticism": round(rng.uniform(0.10, 0.90), 2),
        }
        roster.append(
            CastMember(
                character_id=cid,
                display_name=name,
                faction=faction,
                narrative_slot=slot,
                succession_rank=rank,
                alive=True,
                ocean=ocean,
            )
        )

    # Determine succession target when Protagonist is eliminated mid-story
    protag_traj = arch_perm.get("protagonist_trajectory", "TRIUMPH_ASCENDANT")
    candidates = [m for m in roster if m.character_id != "char_protag_01" and m.narrative_slot != "antagonist"]
    candidates.sort(key=lambda m: m.succession_rank)

    if protag_traj == "IRRELEVANT_BYSTANDER":
        bystanders = [m for m in candidates if m.narrative_slot == "bystander"]
        successor = bystanders[0] if bystanders else (candidates[0] if candidates else roster[1])
    elif protag_traj == "CORRUPTION_INVERSION":
        wildcards = [m for m in candidates if m.narrative_slot == "wildcard"]
        successor = wildcards[0] if wildcards else (candidates[0] if candidates else roster[1])
    else:
        successor = candidates[0] if candidates else roster[1]

    return {
        "cast_count": len(roster),
        "active_focal_id": "char_protag_01",
        "designated_successor_id": successor.character_id,
        "designated_successor_name": successor.display_name,
        "handoff_trigger": (
            "ACT_2_DECAPITATION" if protag_traj == "EARLY_DECAPITATION"
            else "ACT_3_ELIMINATION" if not arch_perm.get("protagonist_survives", True)
            else "NONE"
        ),
        "members": [asdict(m) for m in roster],
    }
