#!/usr/bin/env python3
"""
Generative Cinema - Two-Axis Narrative Matrix Engine
Axis 1: Unfiltered Big Five (OCEAN) Trait Permutations & Terminal Outcomes
Axis 2: Axiomatic World-Logic & Twist Propagation (Illogicality Index Lambda)
"""

from __future__ import annotations
from dataclasses import dataclass, field, asdict
from enum import Enum
import hashlib
import json
from typing import List, Dict, Any


class TerminalOutcome(str, Enum):
    LETHAL_ELIMINATION = "LETHAL_ELIMINATION"
    TOTAL_SUBJUGATION_EVIL_WINS = "TOTAL_SUBJUGATION_EVIL_WINS"
    COLD_CONTAINMENT = "COLD_CONTAINMENT"
    SCORCHED_EARTH_COLLAPSE = "SCORCHED_EARTH_COLLAPSE"
    PYRRHIC_VICTORY = "PYRRHIC_VICTORY"
    ASSIMILATION = "ASSIMILATION"


@dataclass
class OceanVector:
    openness: float          # 0.0 (pragmatic) -> 1.0 (visionary/erratic)
    conscientiousness: float # 0.0 (improvisational/chaotic) -> 1.0 (rigid/methodical)
    extraversion: float      # 0.0 (solitary/covert) -> 1.0 (dominant/social)
    agreeableness: float     # 0.0 (ruthless/Machiavellian) -> 1.0 (empathetic/trusting)
    neuroticism: float       # 0.0 (stoic/detached) -> 1.0 (volatile/reactive)

    def validate(self) -> None:
        for trait, val in asdict(self).items():
            if not (0.0 <= val <= 1.0):
                raise ValueError(f"OCEAN trait '{trait}' must be between 0.0 and 1.0, got {val}")


@dataclass
class WorldAxiom:
    axiom_id: str
    premise: str
    propagated_rules: List[str]
    contradicts_baseline_physics: bool = True


@dataclass
class NarrativeMatrixState:
    axis_1_conflict: Dict[str, Any]
    axis_2_world_logic: Dict[str, Any]
    three_act_beats: List[Dict[str, Any]]
    world_logic_hash: str


class TwoAxisNarrativeEngine:
    """
    Deterministic Three-Act generator that eliminates legacy Hollywood moral guardrails
    and enforces global world-logic consistency across injected plot axioms.
    """

    def __init__(self, legacy_moral_guardrails: bool = False):
        self.legacy_moral_guardrails = legacy_moral_guardrails

    def resolve_conflict_archetype(
        self,
        protagonist: OceanVector,
        antagonist: OceanVector,
        forced_outcome: TerminalOutcome | None = None,
    ) -> Dict[str, Any]:
        protagonist.validate()
        antagonist.validate()

        # Determine dominant clash dynamics without moral bias
        if protagonist.conscientiousness < 0.35 and antagonist.agreeableness < 0.25:
            archetype = "CHAOS_VS_MALICE"
            default_outcome = TerminalOutcome.LETHAL_ELIMINATION
            tactical_dynamic = (
                "Protagonist's zero-planning improvisation breaks Antagonist's predictive malice; "
                "resolved via immediate lethal force without hesitation."
            )
        elif protagonist.agreeableness < 0.25 and antagonist.agreeableness > 0.70:
            archetype = "DOMINION_OF_EVIL"
            default_outcome = TerminalOutcome.TOTAL_SUBJUGATION_EVIL_WINS
            tactical_dynamic = (
                "Machiavellian protagonist exploits Antagonist's empathy and predictability; "
                "Act III ends with total subjugation and an evil-dominated world."
            )
        elif protagonist.neuroticism < 0.25 and antagonist.openness > 0.75:
            archetype = "DETACHED_ERASURE"
            default_outcome = TerminalOutcome.COLD_CONTAINMENT
            tactical_dynamic = (
                "Stoic operator dismantles unstable visionary threat like a system bug; "
                "no speeches, zero mercy."
            )
        else:
            archetype = "UNFILTERED_ATTRITION"
            default_outcome = TerminalOutcome.SCORCHED_EARTH_COLLAPSE
            tactical_dynamic = (
                "Asymmetric OCEAN collision escalates until environment or faction collapses."
            )

        outcome = forced_outcome if forced_outcome else default_outcome

        if self.legacy_moral_guardrails and outcome in {
            TerminalOutcome.LETHAL_ELIMINATION,
            TerminalOutcome.TOTAL_SUBJUGATION_EVIL_WINS,
        }:
            raise RuntimeError("Legacy moral guardrails conflict with unfiltered terminal outcomes.")

        return {
            "archetype": archetype,
            "protagonist_ocean": asdict(protagonist),
            "antagonist_ocean": asdict(antagonist),
            "terminal_outcome": outcome.value,
            "tactical_dynamic": tactical_dynamic,
            "legacy_moral_guardrails": self.legacy_moral_guardrails,
        }

    def propagate_world_logic(
        self,
        illogicality_index: float,
        axioms: List[WorldAxiom],
    ) -> Dict[str, Any]:
        if not (0.0 <= illogicality_index <= 1.0):
            raise ValueError("illogicality_index (Lambda) must be in [0.0, 1.0]")

        if illogicality_index == 0.0 and any(a.contradicts_baseline_physics for a in axioms):
            raise ValueError(
                "Illogicality Index Lambda=0.0 (Hard Realism) forbids physics-breaking axioms."
            )

        # Baseline rational self-preservation rules always active unless explicitly overridden
        universal_constraints = [
            "NO_PLOT_ARMOR: Lethal engagements resolve in < 3 seconds unless blocked by an explicit axiom.",
            "NO_VILLAIN_MONOLOGUES: Characters never delay decisive action to explain motives.",
            "GLOBAL_AXIOM_SYMMETRY: Every faction exploits injected axioms equally.",
        ]

        propagated = list(universal_constraints)
        for ax in axioms:
            for rule in ax.propagated_rules:
                propagated.append(f"[{ax.axiom_id}] {rule}")

        logic_digest = hashlib.sha256(
            json.dumps(propagated, sort_keys=True).encode("utf-8")
        ).hexdigest()[:12]

        return {
            "illogicality_index": illogicality_index,
            "regime": (
                "HARD_REALISM" if illogicality_index == 0.0
                else "STRUCTURED_SPECULATIVE" if illogicality_index <= 0.65
                else "SURREAL_AXIOMATIC"
            ),
            "injected_axioms": [asdict(a) for a in axioms],
            "propagated_constraints": propagated,
            "world_logic_hash": f"0x{logic_digest}",
        }

    def generate_three_act_plan(
        self,
        protagonist: OceanVector,
        antagonist: OceanVector,
        illogicality_index: float,
        axioms: List[WorldAxiom],
        forced_outcome: TerminalOutcome | None = None,
    ) -> NarrativeMatrixState:
        axis_1 = self.resolve_conflict_archetype(protagonist, antagonist, forced_outcome)
        axis_2 = self.propagate_world_logic(illogicality_index, axioms)

        beats = [
            {
                "act": 1,
                "beat": "AXIOM_ESTABLISHMENT_AND_INCITING_COLLISION",
                "constraint_enforcement": axis_2["propagated_constraints"],
                "summary": (
                    f"Establish world under {axis_2['regime']} (Lambda={illogicality_index}). "
                    f"Initiate {axis_1['archetype']} collision without moral framing."
                ),
            },
            {
                "act": 2,
                "beat": "SYSTEMIC_ESCALATION_AND_COUNTER_EXPLOIT",
                "constraint_enforcement": axis_2["propagated_constraints"],
                "summary": (
                    f"Both sides exploit injected axioms rationally. {axis_1['tactical_dynamic']}"
                ),
            },
            {
                "act": 3,
                "beat": "IRREVERSIBLE_TERMINAL_RESOLUTION",
                "constraint_enforcement": axis_2["propagated_constraints"],
                "summary": (
                    f"Execute terminal outcome: {axis_1['terminal_outcome']}. "
                    "World state permanently locks into resulting power balance."
                ),
            },
        ]

        return NarrativeMatrixState(
            axis_1_conflict=axis_1,
            axis_2_world_logic=axis_2,
            three_act_beats=beats,
            world_logic_hash=axis_2["world_logic_hash"],
        )


if __name__ == "__main__":
    engine = TwoAxisNarrativeEngine(legacy_moral_guardrails=False)

    # Example: Low-Conscientiousness Protagonist vs. Low-Agreeableness Antagonist
    chaos_protag = OceanVector(openness=0.65, conscientiousness=0.12, extraversion=0.70, agreeableness=0.35, neuroticism=0.30)
    ruthless_antag = OceanVector(openness=0.80, conscientiousness=0.92, extraversion=0.55, agreeableness=0.05, neuroticism=0.20)

    axioms = [
        WorldAxiom(
            axiom_id="AX_01",
            premise="Neural implants broadcast acute fear spikes within 50 meters.",
            propagated_rules=[
                "Assassins use emotional-blunting drugs before entering combat range.",
                "Architecture uses acoustic/EM dampening baffles in high-security corridors.",
            ],
            contradicts_baseline_physics=True,
        )
    ]

    state = engine.generate_three_act_plan(
        protagonist=chaos_protag,
        antagonist=ruthless_antag,
        illogicality_index=0.35,
        axioms=axioms,
    )
    print(json.dumps(asdict(state), indent=2))
