#!/usr/bin/env python3
"""
Generative Cinema - Big Arch Character Formula Hacker
Permutes all 288 combinations of Protagonist Trajectory x Antagonist Trajectory x Act III Resolution,
eliminating the legacy bias that the protagonist must overcome conflict or survive.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from enum import Enum
import hashlib
import random
from typing import Dict, List, Optional, Tuple

class ProtagonistTrajectory(str, Enum):
    TRIUMPH_ASCENDANT = "TRIUMPH_ASCENDANT"
    FATAL_FLAW_COLLAPSE = "FATAL_FLAW_COLLAPSE"
    CORRUPTION_INVERSION = "CORRUPTION_INVERSION"
    IRRELEVANT_BYSTANDER = "IRRELEVANT_BYSTANDER"
    PYRRHIC_HOLLOWING = "PYRRHIC_HOLLOWING"
    EARLY_DECAPITATION = "EARLY_DECAPITATION"

class AntagonistTrajectory(str, Enum):
    SHATTERED_DEFEAT = "SHATTERED_DEFEAT"
    ABSOLUTE_DOMINION = "ABSOLUTE_DOMINION"
    UNSCATHED_INDIFFERENCE = "UNSCATHED_INDIFFERENCE"
    MUTUAL_ANNIHILATION = "MUTUAL_ANNIHILATION"
    MARTYR_CATALYST = "MARTYR_CATALYST"
    STRUCTURAL_ABSORPTION = "STRUCTURAL_ABSORPTION"

class ResolutionPermutation(str, Enum):
    PROTAGONIST_PREVAILS = "PROTAGONIST_PREVAILS"
    ANTAGONIST_TRIUMPHS = "ANTAGONIST_TRIUMPHS"
    LATE_ACT_REVERSAL_FAILURE = "LATE_ACT_REVERSAL_FAILURE"
    MUTUAL_EXTINCTION = "MUTUAL_EXTINCTION"
    DYSTOPIAN_LOCK_IN = "DYSTOPIAN_LOCK_IN"
    CHAOTIC_POWER_VACUUM = "CHAOTIC_POWER_VACUUM"
    CYCLICAL_TRAP = "CYCLICAL_TRAP"
    COSMIC_STALEMATE = "COSMIC_STALEMATE"

@dataclass
class BigArchPermutation:
    permutation_index: int
    total_permutations: int
    protagonist_trajectory: str
    antagonist_trajectory: str
    resolution_state: str
    protagonist_survives: bool
    conflict_overcome: bool
    act_1_directive: str
    act_2_directive: str
    act_3_directive: str
    arch_signature: str

def compute_all_permutations() -> List[Tuple[ProtagonistTrajectory, AntagonistTrajectory, ResolutionPermutation]]:
    combos = []
    for p in ProtagonistTrajectory:
        for a in AntagonistTrajectory:
            for r in ResolutionPermutation:
                combos.append((p, a, r))
    return combos

def build_big_arch_permutation(
    protag_ocean: Dict[str, float],
    antag_ocean: Dict[str, float],
    seed: Optional[int] = None,
    protag_traj: Optional[str] = None,
    antag_traj: Optional[str] = None,
    resolution: Optional[str] = None,
    forbid_hero_win: bool = False,
) -> BigArchPermutation:
    all_combos = compute_all_permutations()
    rng = random.Random(seed)

    if forbid_hero_win:
        candidates = [
            c for c in all_combos
            if c[0] != ProtagonistTrajectory.TRIUMPH_ASCENDANT
            and c[2] != ResolutionPermutation.PROTAGONIST_PREVAILS
        ]
    else:
        candidates = all_combos

    if protag_traj and antag_traj and resolution:
        chosen = (
            ProtagonistTrajectory(protag_traj),
            AntagonistTrajectory(antag_traj),
            ResolutionPermutation(resolution),
        )
    else:
        chosen = rng.choice(candidates)
        if protag_traj:
            chosen = (ProtagonistTrajectory(protag_traj), chosen[1], chosen[2])
        if antag_traj:
            chosen = (chosen[0], AntagonistTrajectory(antag_traj), chosen[2])
        if resolution:
            chosen = (chosen[0], chosen[1], ResolutionPermutation(resolution))

    p_t, a_t, r_s = chosen
    idx = all_combos.index(chosen)

    protag_survives = p_t not in {
        ProtagonistTrajectory.FATAL_FLAW_COLLAPSE,
        ProtagonistTrajectory.EARLY_DECAPITATION,
        ProtagonistTrajectory.IRRELEVANT_BYSTANDER,
    } and r_s not in {
        ResolutionPermutation.MUTUAL_EXTINCTION,
    }

    conflict_overcome = (
        p_t == ProtagonistTrajectory.TRIUMPH_ASCENDANT
        and r_s == ResolutionPermutation.PROTAGONIST_PREVAILS
    )

    act_1 = (
        f"Establish Protagonist (A={protag_ocean.get('agreeableness', 0.5):.2f}, "
        f"C={protag_ocean.get('conscientiousness', 0.5):.2f}) on trajectory [{p_t.value}] "
        f"against Antagonist [{a_t.value}]."
    )
    if p_t == ProtagonistTrajectory.EARLY_DECAPITATION:
        act_2 = (
            "MIDPOINT DECAPITATION: Protagonist is killed or permanently neutralized in Act II. "
            "Narrative perspective transfers coldly to surviving faction."
        )
    elif p_t == ProtagonistTrajectory.CORRUPTION_INVERSION:
        act_2 = (
            "MORAL INVERSION: Protagonist abandons original goal and adopts methods more ruthless "
            "than the Antagonist."
        )
    else:
        act_2 = (
            f"ESCALATION WITHOUT PLOT ARMOR: {p_t.value} collides with {a_t.value}; "
            "every tactical mistake carries permanent, irreversible cost."
        )

    act_3 = (
        f"RESOLUTION [{r_s.value}]: Protagonist survives={protag_survives}, "
        f"Conflict overcome={conflict_overcome}. Final world state locks permanently."
    )

    sig = hashlib.sha256(f"{p_t.value}:{a_t.value}:{r_s.value}".encode("utf-8")).hexdigest()[:10]

    return BigArchPermutation(
        permutation_index=idx,
        total_permutations=len(all_combos),
        protagonist_trajectory=p_t.value,
        antagonist_trajectory=a_t.value,
        resolution_state=r_s.value,
        protagonist_survives=protag_survives,
        conflict_overcome=conflict_overcome,
        act_1_directive=act_1,
        act_2_directive=act_2,
        act_3_directive=act_3,
        arch_signature=f"ARCH_{sig}",
    )

if __name__ == "__main__":
    import json
    sample = build_big_arch_permutation(
        {"openness": 0.6, "conscientiousness": 0.2, "extraversion": 0.7, "agreeableness": 0.4, "neuroticism": 0.5},
        {"openness": 0.8, "conscientiousness": 0.9, "extraversion": 0.6, "agreeableness": 0.05, "neuroticism": 0.2},
        seed=42,
        forbid_hero_win=True,
    )
    print(json.dumps(asdict(sample), indent=2))
