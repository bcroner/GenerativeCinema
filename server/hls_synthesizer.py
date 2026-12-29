#!/usr/bin/env python3
"""
Generative Cinema - AI Dialogue & Live HLS Segment Synthesizer
Generates Three-Act dialogue scripts and .m3u8 / .ts segments from Two-Axis NarrativeMatrix state.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from typing import Dict, Any, List

def synthesize_dialogue_script(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
    matrix = payload["narrative_matrix"]
    axis1 = matrix["axis_1_conflict"]
    axis2 = matrix["axis_2_world_logic"]
    archetype = axis1["archetype"]
    outcome = axis1["terminal_outcome"]
    constraints = axis2["propagated_constraints"]

    beats_out = []
    for beat in matrix["three_act_beats"]:
        act = beat["act"]
        if act == 1:
            line = (
                f"[ACT I - {axis2['regime']} | Lambda={axis2['illogicality_index']}] "
                f"Active Constraints: {len(constraints)}. Collision initiated: {archetype}."
            )
        elif act == 2:
            line = (
                f"[ACT II - ESCALATION] {axis1['tactical_dynamic']} "
                f"Enforcing world hash {axis2['world_logic_hash']}."
            )
        else:
            line = (
                f"[ACT III - TERMINAL RESOLUTION: {outcome}] "
                f"Legacy guardrails=OFF. Irreversible state lock."
            )
        beats_out.append({
            "act": act,
            "beat": beat["beat"],
            "dialogue_cue": line,
            "duration_sec": 4.0,
        })
    return beats_out

def build_hls_stream(payload: Dict[str, Any], output_dir: str = "live") -> Dict[str, Any]:
    os.makedirs(output_dir, exist_ok=True)
    script_cues = synthesize_dialogue_script(payload)

    script_path = os.path.join(output_dir, "script.json")
    with open(script_path, "w", encoding="utf-8") as f:
        json.dump(script_cues, f, indent=2)

    manifest_path = os.path.join(output_dir, "stream.m3u8")
    ffmpeg_bin = shutil.which("ffmpeg")
    segment_files = []

    for cue in script_cues:
        seg_name = f"act_{cue['act']}.ts"
        seg_path = os.path.join(output_dir, seg_name)
        if ffmpeg_bin:
            cmd = [
                ffmpeg_bin, "-y", "-loglevel", "error",
                "-f", "lavfi", "-i", "color=c=0x101820:s=1280x720:d=4",
                "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
                "-t", "4", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-shortest", seg_path,
            ]
            subprocess.run(cmd, check=False)
        else:
            with open(seg_path, "wb") as f:
                f.write(b"\x47\x40\x00\x10" + cue["dialogue_cue"].encode("utf-8"))
        segment_files.append(seg_name)

    lines = [
        "#EXTM3U",
        "#EXT-X-VERSION:3",
        "#EXT-X-TARGETDURATION:4",
        "#EXT-X-MEDIA-SEQUENCE:0",
    ]
    for seg in segment_files:
        lines.append("#EXTINF:4.0,")
        lines.append(seg)
    lines.append("#EXT-X-ENDLIST")

    with open(manifest_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    return {
        "manifest_path": manifest_path,
        "script_path": script_path,
        "segments": segment_files,
        "ffmpeg_rendered": bool(ffmpeg_bin),
        "cues": script_cues,
    }
