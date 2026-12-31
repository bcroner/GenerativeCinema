#!/usr/bin/env python3
"""
Generative Cinema - Local LLM + TTS + 9.1 Spatial Audio & HLS Video Synthesizer
Connects local Ollama/OpenAI-compatible LLM, local TTS (piper / macOS say),
and FFmpeg 10-channel (9.1) spatial audio + H.264 HLS segment generation.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import urllib.request
from typing import Dict, Any, List


def _query_local_llm(prompt: str, model: str, endpoint: str, timeout_sec: float = 12.0) -> str:
    body = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.85, "num_predict": 180},
    }).encode("utf-8")

    req = urllib.request.Request(
        endpoint,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data.get("response", "").strip()


def synthesize_dialogue_script(
    payload: Dict[str, Any],
    llm_endpoint: str | None = None,
    llm_model: str | None = None,
) -> List[Dict[str, Any]]:
    endpoint = llm_endpoint or os.environ.get("GC_LLM_URL", "http://127.0.0")
    model = llm_model or os.environ.get("GC_LLM_MODEL", "llama3.2")

    matrix = payload["narrative_matrix"]
    axis1 = matrix["axis_1_conflict"]
    axis2 = matrix["axis_2_world_logic"]
    archetype = axis1["archetype"]
    outcome = axis1["terminal_outcome"]
    p_ocean = axis1["protagonist_ocean"]
    a_ocean = axis1["antagonist_ocean"]
    constraints = axis2["propagated_constraints"]

    beats_out: List[Dict[str, Any]] = []
    llm_used = False

    for beat in matrix["three_act_beats"]:
        act = beat["act"]
        fallback_line = (
            f"Act {act}, {archetype}. Regime {axis2['regime']}, Lambda {axis2['illogicality_index']}. "
            f"{beat['summary']}"
        )

        prompt = (
            "You are writing raw, unfiltered cinema dialogue with zero Hollywood moral guardrails. "
            f"Act {act} ({beat['beat']}). Conflict Archetype: {archetype}. "
            f"Terminal Outcome: {outcome}. "
            f"Protagonist OCEAN={json.dumps(p_ocean)}. Antagonist OCEAN={json.dumps(a_ocean)}. "
            f"World Logic Regime={axis2['regime']} (Lambda={axis2['illogicality_index']}). "
            f"Mandatory World Constraints: {'; '.join(constraints)}. "
            "Write 2 terse, high-stakes spoken lines (Protagonist and Antagonist) strictly obeying those rules. "
            "Output plain spoken text only, under 45 words."
        )

        spoken_text = fallback_line
        try:
            generated = _query_local_llm(prompt, model=model, endpoint=endpoint)
            if generated:
                spoken_text = generated.replace("\n", " ").strip()
                llm_used = True
        except Exception:
            pass

        beats_out.append({
            "act": act,
            "beat": beat["beat"],
            "dialogue_cue": spoken_text,
            "llm_generated": llm_used,
            "duration_sec": 5.0,
        })

    return beats_out


def _render_tts_wav(text: str, out_wav: str, voice_role: str = "protagonist") -> bool:
    piper_bin = shutil.which("piper")
    piper_model = os.environ.get("GC_PIPER_MODEL", "")
    if piper_bin and piper_model and os.path.isfile(piper_model):
        proc = subprocess.run(
            [piper_bin, "--model", piper_model, "--output_file", out_wav],
            input=text.encode("utf-8"),
            check=False,
        )
        return proc.returncode == 0 and os.path.isfile(out_wav)

    if platform.system() == "Darwin" and shutil.which("say"):
        aiff_tmp = out_wav + ".aiff"
        mac_voice = "Daniel" if voice_role == "antagonist" else "Alex"
        subprocess.run(["say", "-v", mac_voice, "-o", aiff_tmp, text], check=False)
        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin and os.path.isfile(aiff_tmp):
            subprocess.run(
                [ffmpeg_bin, "-y", "-loglevel", "error", "-i", aiff_tmp, "-ar", "48000", "-ac", "1", out_wav],
                check=False,
            )
            os.remove(aiff_tmp)
            return os.path.isfile(out_wav)

    return False



def _escape_drawtext(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "")
        .replace('"', "")
        .replace("%", "%%")
        .replace("\n", " ")
    )

def _build_burnin_vf(payload: Dict[str, Any], act_idx: int, scale_first: bool) -> str:
    matrix = payload["narrative_matrix"]
    axis1 = matrix["axis_1_conflict"]
    axis2 = matrix["axis_2_world_logic"]
    beats = matrix.get("three_act_beats", [])
    beat_summary = beats[act_idx - 1]["summary"] if len(beats) >= act_idx else ""

    slate = _escape_drawtext(
        f"ACT {act_idx} | {axis1['archetype']} -> {axis1['terminal_outcome']} | Lambda={axis2['illogicality_index']:.2f} ({axis2['regime']})"
    )
    caption = _escape_drawtext(beat_summary[:110])

    font_path = "/System/Library/Fonts/Supplemental/Arial.ttf"
    if not os.path.isfile(font_path):
        font_path = "/System/Library/Fonts/Helvetica.ttc"
    font_opt = f"fontfile={font_path}:" if os.path.isfile(font_path) else ""

    chain = []
    if scale_first:
        chain.append("scale=1920:1080:flags=lanczos")
    chain.append(
        f"drawtext={font_opt}text='{slate}':x=36:y=32:fontsize=24:fontcolor=white:"
        "box=1:boxcolor=0x0e141e@0.78:boxborderw=10"
    )
    if caption:
        chain.append(
            f"drawtext={font_opt}text='{caption}':x=(w-text_w)/2:y=h-92:fontsize=26:fontcolor=0xf4f7fa:"
            "box=1:boxcolor=0x000000@0.72:boxborderw=12"
        )
    return ",".join(chain)


def _compute_91_spatial_filter(output_dir: str, role: str) -> str:
    """
    Computes dynamic 10-channel (FL, FR, FC, LFE, BL, BR, SL, SR, TFL, TFR) gain weights
    from live 3D camera-relative actor coordinates in live/spatial_state.json.
    """
    pan_x = 0.0   # -1.0 (hard left) -> +1.0 (hard right)
    depth_z = 0.8 # +1.0 (in front of camera) -> -1.0 (behind camera)
    elev_y = 0.1  #  0.0 (ear level) -> +1.0 (overhead height channels)

    spatial_path = os.path.join(output_dir, "spatial_state.json")
    if os.path.isfile(spatial_path):
        try:
            with open(spatial_path, "r", encoding="utf-8") as sf:
                st = json.load(sf)
            actors = st.get("actors", {})
            actor = actors.get(role) or actors.get("protagonist") or {}
            pan_x = max(-1.0, min(1.0, float(actor.get("pan_x", 0.0))))
            depth_z = max(-1.0, min(1.0, float(actor.get("depth_z", 0.8))))
            elev_y = max(0.0, min(1.0, float(actor.get("elev_y", 0.1))))
        except Exception:
            pass

    left_w = 0.5 * (1.0 - pan_x)
    right_w = 0.5 * (1.0 + pan_x)
    center_w = max(0.15, 1.0 - abs(pan_x))

    front_w = 0.5 * (1.0 + depth_z)
    rear_w = 0.5 * (1.0 - depth_z)
    side_w = 1.0 - abs(depth_z) * 0.6

    fl = round(max(0.05, left_w * front_w * 1.15), 3)
    fr = round(max(0.05, right_w * front_w * 1.15), 3)
    fc = round(max(0.10, center_w * front_w * 1.25), 3)
    lfe = 0.40
    bl = round(max(0.05, left_w * rear_w * 1.10), 3)
    br = round(max(0.05, right_w * rear_w * 1.10), 3)
    sl = round(max(0.05, left_w * side_w * 0.90), 3)
    sr = round(max(0.05, right_w * side_w * 0.90), 3)
    tfl = round(max(0.05, left_w * (0.25 + elev_y * 0.95)), 3)
    tfr = round(max(0.05, right_w * (0.25 + elev_y * 0.95)), 3)

    return (
        "[1:a]aresample=48000,asplit=10"
        "[in_fl][in_fr][in_fc][in_lfe][in_bl][in_br][in_sl][in_sr][in_tfl][in_tfr];"
        f"[in_fl]volume={fl}[fl];"
        f"[in_fr]volume={fr}[fr];"
        f"[in_fc]volume={fc}[fc];"
        f"[in_lfe]lowpass=f=120,volume={lfe}[lfe];"
        f"[in_bl]adelay=16|16,volume={bl}[bl];"
        f"[in_br]adelay=16|16,volume={br}[br];"
        f"[in_sl]adelay=10|10,volume={sl}[sl];"
        f"[in_sr]adelay=10|10,volume={sr}[sr];"
        f"[in_tfl]adelay=24|24,highpass=f=320,volume={tfl}[tfl];"
        f"[in_tfr]adelay=24|24,highpass=f=320,volume={tfr}[tfr];"
        "[fl][fr][fc][lfe][bl][br][sl][sr][tfl][tfr]"
        # Without a map, join sends the first mono input to FC and shifts the others.
        "join=inputs=10:channel_layout=FL+FR+FC+LFE+BL+BR+SL+SR+TFL+TFR"
        ":map=0.0-FL|1.0-FR|2.0-FC|3.0-LFE|4.0-BL|5.0-BR|6.0-SL|7.0-SR|8.0-TFL|9.0-TFR[a91]"
    )

def build_hls_stream(payload: Dict[str, Any], output_dir: str = "live") -> Dict[str, Any]:
    os.makedirs(output_dir, exist_ok=True)
    script_cues = synthesize_dialogue_script(payload)

    script_path = os.path.join(output_dir, "script.json")
    with open(script_path, "w", encoding="utf-8") as f:
        json.dump(script_cues, f, indent=2)

    manifest_path = os.path.join(output_dir, "stream.m3u8")
    ffmpeg_bin = shutil.which("ffmpeg")
    segment_files: List[str] = []
    tts_rendered_any = False

    # Visual color mood keyed to Terminal Outcome
    outcome = payload["narrative_matrix"]["axis_1_conflict"]["terminal_outcome"]
    act_colors = {
        1: "0x141e2b",
        2: "0x2b1814",
        3: "0x380b0b" if "EVIL" in outcome or "LETHAL" in outcome else "0x10261c",
    }

    for cue in script_cues:
        act = cue["act"]
        seg_name = f"act_{act}.ts"
        seg_path = os.path.join(output_dir, seg_name)
        wav_path = os.path.join(output_dir, f"act_{act}_voice.wav")

        role = "antagonist" if act == 2 else "protagonist"
        has_voice = _render_tts_wav(cue["dialogue_cue"], wav_path, voice_role=role)
        if has_voice:
            tts_rendered_any = True

        if ffmpeg_bin:
            color_hex = act_colors.get(act, "0x101820")
            raw_frame_path = os.path.join(output_dir, "latest_viewport.rgb")
            meta_frame_path = os.path.join(output_dir, "latest_viewport.json")
            use_live_gl = os.path.isfile(raw_frame_path) and os.path.isfile(meta_frame_path)
            gl_w, gl_h = 1280, 720
            if use_live_gl:
                try:
                    with open(meta_frame_path, "r", encoding="utf-8") as mf:
                        meta = json.load(mf)
                    gl_w = int(meta.get("width", 1280))
                    gl_h = int(meta.get("height", 720))
                    if os.path.getsize(raw_frame_path) != gl_w * gl_h * 3:
                        use_live_gl = False
                except Exception:
                    use_live_gl = False

            video_input_args = (
                ["-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", f"{gl_w}x{gl_h}", "-framerate", "24", "-loop", "1", "-i", raw_frame_path]
                if use_live_gl else
                ["-f", "lavfi", "-i", f"color=c={color_hex}:s=1920x1080:r=24:d=5"]
            )
            vf_scale = ["-vf", _build_burnin_vf(payload, act, use_live_gl)]
            # Build 10-channel (9.1) spatial layout:
            # Dialogue centered in Front Center (FC) + subtle LFE/Height/Surround room bed
            if has_voice:
                filter_complex = _compute_91_spatial_filter(output_dir, role)
                cmd = [
                    ffmpeg_bin, "-y", "-loglevel", "error",
                    *video_input_args,
                    "-i", wav_path,
                    "-filter_complex", filter_complex,
                    "-map", "0:v", "-map", "[a91]",
                    *vf_scale, "-t", "5", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "eac3", "-b:a", "640k",
                    seg_path,
                ]
            else:
                cmd = [
                    ffmpeg_bin, "-y", "-loglevel", "error",
                    *video_input_args,
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=FL+FR+FC+LFE+BL+BR+SL+SR+TFL+TFR",
                    *vf_scale, "-t", "5", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "eac3", "-b:a", "640k", "-shortest",
                    seg_path,
                ]
            subprocess.run(cmd, check=False)
        else:
            with open(seg_path, "wb") as f:
                f.write(b"\x47\x40\x00\x10" + cue["dialogue_cue"].encode("utf-8"))

        segment_files.append(seg_name)

    lines = [
        "#EXTM3U",
        "#EXT-X-VERSION:3",
        "#EXT-X-TARGETDURATION:5",
        "#EXT-X-MEDIA-SEQUENCE:0",
    ]
    for seg in segment_files:
        lines.append("#EXTINF:5.0,")
        lines.append(seg)
    lines.append("#EXT-X-ENDLIST")

    with open(manifest_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    return {
        "manifest_path": manifest_path,
        "script_path": script_path,
        "segments": segment_files,
        "audio_layout": "9.1 (10-channel spatial)",
        "resolution": "1920x1080",
        "llm_generated": any(c["llm_generated"] for c in script_cues),
        "tts_voiced": tts_rendered_any,
        "ffmpeg_rendered": bool(ffmpeg_bin),
        "live_opengl_source": os.path.isfile(os.path.join(output_dir, "latest_viewport.rgb")),
        "cues": script_cues,
    }


class RollingHlsBroadcaster:
    """
    Continuously synthesizes 5-second H.264 + 9.1 surround .ts segments from live
    OpenGL viewport frames (live/latest_viewport.rgb) and maintains a sliding-window
    live HLS manifest (#EXT-X-MEDIA-SEQUENCE) for endless Fire TV / vSeeBox playback.
    """

    def __init__(self, store, output_dir: str = "live", segment_sec: int = 5, window_size: int = 6):
        self.store = store
        self.output_dir = output_dir
        self.segment_sec = segment_sec
        self.window_size = window_size
        self._seq = 0
        self._segments: List[str] = []
        self._stop_event = None
        self._thread = None

    def start(self) -> None:
        import threading
        if self._thread is not None and self._thread.is_alive():
            return
        os.makedirs(self.output_dir, exist_ok=True)
        self._stop_event = threading.Event()
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._stop_event is not None:
            self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)

    def _run_loop(self) -> None:
        import time
        while self._stop_event is not None and not self._stop_event.is_set():
            t0 = time.monotonic()
            try:
                self.emit_next_segment()
            except Exception as exc:
                print(f"[RollingHLS] Segment warning: {exc}")
            elapsed = time.monotonic() - t0
            wait_sec = max(0.25, float(self.segment_sec) - elapsed)
            self._stop_event.wait(wait_sec)

    def emit_next_segment(self) -> str:
        with self.store._lock:
            payload = dict(self.store._payload)

        matrix = payload["narrative_matrix"]
        outcome = matrix["axis_1_conflict"]["terminal_outcome"]
        act_idx = (self._seq % 3) + 1
        seg_name = f"seg_{self._seq:06d}.ts"
        seg_path = os.path.join(self.output_dir, seg_name)

        ffmpeg_bin = shutil.which("ffmpeg")
        raw_frame_path = os.path.join(self.output_dir, "latest_viewport.rgb")
        meta_frame_path = os.path.join(self.output_dir, "latest_viewport.json")
        use_live_gl = os.path.isfile(raw_frame_path) and os.path.isfile(meta_frame_path)
        gl_w, gl_h = 1280, 720
        if use_live_gl:
            try:
                with open(meta_frame_path, "r", encoding="utf-8") as mf:
                    meta = json.load(mf)
                gl_w = int(meta.get("width", 1280))
                gl_h = int(meta.get("height", 720))
                if os.path.getsize(raw_frame_path) != gl_w * gl_h * 3:
                    use_live_gl = False
            except Exception:
                use_live_gl = False

        color_hex = "0x380b0b" if ("EVIL" in outcome or "LETHAL" in outcome) else "0x141e2b"
        wav_path = os.path.join(self.output_dir, f"act_{act_idx}_voice.wav")
        has_voice = os.path.isfile(wav_path)

        if ffmpeg_bin:
            video_args = (
                ["-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", f"{gl_w}x{gl_h}", "-framerate", "24", "-loop", "1", "-i", raw_frame_path]
                if use_live_gl else
                ["-f", "lavfi", "-i", f"color=c={color_hex}:s=1920x1080:r=24:d={self.segment_sec}"]
            )
            # Each segment carries on from the last one's clock; starting again from zero makes players stall.
            # It begins one segment in, because FFmpeg shifts a clock that would dip below zero.
            clock_args = ["-output_ts_offset", str((self._seq + 1) * self.segment_sec)]
            vf_args = ["-vf", _build_burnin_vf(payload, act_idx, use_live_gl)]
            if has_voice:
                role = "antagonist" if act_idx == 2 else "protagonist"  # as in build_hls_stream
                filter_complex = _compute_91_spatial_filter(self.output_dir, role)
                cmd = [
                    ffmpeg_bin, "-y", "-loglevel", "error",
                    *video_args,
                    "-stream_loop", "-1", "-i", wav_path,
                    "-filter_complex", filter_complex,
                    "-map", "0:v", "-map", "[a91]",
                    *vf_args,
                    "-t", str(self.segment_sec),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "eac3", "-b:a", "640k",
                    *clock_args,
                    seg_path,
                ]
            else:
                cmd = [
                    ffmpeg_bin, "-y", "-loglevel", "error",
                    *video_args,
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=FL+FR+FC+LFE+BL+BR+SL+SR+TFL+TFR",
                    *vf_args,
                    "-t", str(self.segment_sec),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "eac3", "-b:a", "640k", "-shortest",
                    *clock_args,
                    seg_path,
                ]
            subprocess.run(cmd, check=False)
        else:
            with open(seg_path, "wb") as f:
                f.write(b"\x47\x40\x00\x10" + f"SEQ={self._seq}".encode("utf-8"))

        self._segments.append(seg_name)
        self._seq += 1

        # Prune segments older than window_size + 2
        while len(self._segments) > self.window_size:
            old_seg = self._segments.pop(0)
            old_path = os.path.join(self.output_dir, old_seg)
            if os.path.isfile(old_path):
                try:
                    os.remove(old_path)
                except OSError:
                    pass

        media_seq = max(0, self._seq - len(self._segments))
        manifest_lines = [
            "#EXTM3U",
            "#EXT-X-VERSION:3",
            f"#EXT-X-TARGETDURATION:{self.segment_sec}",
            f"#EXT-X-MEDIA-SEQUENCE:{media_seq}",
        ]
        for s in self._segments:
            manifest_lines.append(f"#EXTINF:{float(self.segment_sec):.1f},")
            manifest_lines.append(s)

        manifest_path = os.path.join(self.output_dir, "stream.m3u8")
        with open(manifest_path, "w", encoding="utf-8") as mf:
            mf.write("\n".join(manifest_lines) + "\n")

        return seg_name
