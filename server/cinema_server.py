#!/usr/bin/env python3
"""
Generative Cinema - Live HTTP HLS & Two-Axis Narrative Server (--serve 8080)
Serves GET /scene.json dynamically and supports CLI OCEAN & Illogicality Index (Lambda) flags.
"""
from __future__ import annotations

import argparse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import json
import os
import sys
import threading
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from narrative_matrix import OceanVector, WorldAxiom, TerminalOutcome
from scene_bridge import build_scene_payload
from hls_synthesizer import build_hls_stream, RollingHlsBroadcaster


PRESETS = {
    "chaos_vs_malice": {
        "protagonist": OceanVector(0.65, 0.12, 0.70, 0.35, 0.30),
        "antagonist": OceanVector(0.80, 0.92, 0.55, 0.05, 0.20),
        "outcome": TerminalOutcome.LETHAL_ELIMINATION,
    },
    "dominion_of_evil": {
        "protagonist": OceanVector(0.75, 0.85, 0.80, 0.04, 0.15),
        "antagonist": OceanVector(0.60, 0.80, 0.65, 0.92, 0.40),
        "outcome": TerminalOutcome.TOTAL_SUBJUGATION_EVIL_WINS,
    },
    "detached_erasure": {
        "protagonist": OceanVector(0.25, 0.88, 0.30, 0.20, 0.08),
        "antagonist": OceanVector(0.95, 0.35, 0.75, 0.30, 0.90),
        "outcome": TerminalOutcome.COLD_CONTAINMENT,
    },
    "scorched_earth": {
        "protagonist": OceanVector(0.70, 0.18, 0.90, 0.25, 0.65),
        "antagonist": OceanVector(0.45, 0.95, 0.60, 0.08, 0.35),
        "outcome": TerminalOutcome.SCORCHED_EARTH_COLLAPSE,
    },
}


def parse_ocean(csv_str: str) -> OceanVector:
    parts = [float(x.strip()) for x in csv_str.split(",")]
    if len(parts) != 5:
        raise ValueError("OCEAN vector must have 5 comma-separated floats: O,C,E,A,N")
    vec = OceanVector(*parts)
    vec.validate()
    return vec


class LiveSceneStore:
    def __init__(self, initial_payload: dict):
        self._lock = threading.Lock()
        self._payload = initial_payload
        self._gcc_input = {"seq": 0, "move_x": 0.0, "move_z": 0.0, "action": "NONE", "target_role": "auto"}

    def set_gcc_input(self, move_x: float, move_z: float, action: str, target_role: str = "auto") -> dict:
        with self._lock:
            self._gcc_input["seq"] += 1
            self._gcc_input["move_x"] = float(move_x)
            self._gcc_input["move_z"] = float(move_z)
            self._gcc_input["action"] = str(action)
            self._gcc_input["target_role"] = str(target_role)
            return dict(self._gcc_input)

    def get_gcc_input_bytes(self) -> bytes:
        with self._lock:
            return json.dumps(self._gcc_input).encode("utf-8")

    def get_json_bytes(self) -> bytes:
        with self._lock:
            return json.dumps(self._payload, indent=2).encode("utf-8")

    def update(self, new_payload: dict) -> None:
        with self._lock:
            self._payload = new_payload
        with open("scene.json", "w", encoding="utf-8") as f:
            json.dump(new_payload, f, indent=2)


class GenerativeCinemaHandler(BaseHTTPRequestHandler):
    store: LiveSceneStore = None  # type: ignore

    def _send_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._send_cors_headers()
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/scene.json":
            body = self.store.get_json_bytes()
            self.send_response(200)
            self._send_cors_headers()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif parsed.path.startswith("/live/"):
            rel = parsed.path.lstrip("/")
            if os.path.isfile(rel):
                with open(rel, "rb") as f:
                    body = f.read()
                ctype = "application/vnd.apple.mpegurl" if rel.endswith(".m3u8") else (
                    "video/mp2t" if rel.endswith(".ts") else "application/json"
                )
                self.send_response(200)
                self._send_cors_headers()
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self.send_response(404)
                self._send_cors_headers()
                self.end_headers()
        elif parsed.path == "/gcc/input":
            body = self.store.get_gcc_input_bytes()
            self.send_response(200)
            self._send_cors_headers()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif parsed.path == "/health":
            body = b'{"status":"ok","engine":"GenerativeCinema-TwoAxis"}'
            self.send_response(200)
            self._send_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self._send_cors_headers()
            self.end_headers()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/gcc/input":
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            req = json.loads(raw)
            updated = self.store.set_gcc_input(
                move_x=req.get("move_x", 0.0),
                move_z=req.get("move_z", 0.0),
                action=req.get("action", "NONE"),
                target_role=req.get("target_role", "auto"),
            )
            body = json.dumps(updated).encode("utf-8")
            self.send_response(200)
            self._send_cors_headers()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if parsed.path == "/stream/spatial":
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            os.makedirs("live", exist_ok=True)
            with open("live/spatial_state.json", "w", encoding="utf-8") as sf:
                sf.write(raw)
            self.send_response(200)
            self._send_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", "15")
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')
            return
        if parsed.path == "/stream/frame":
            length = int(self.headers.get("Content-Length", "0"))
            width = int(self.headers.get("X-Frame-Width", "1280"))
            height = int(self.headers.get("X-Frame-Height", "720"))
            if length > 0:
                raw_rgb = self.rfile.read(length)
                os.makedirs("live", exist_ok=True)
                with open("live/latest_viewport.rgb", "wb") as f:
                    f.write(raw_rgb)
                with open("live/latest_viewport.json", "w", encoding="utf-8") as f:
                    json.dump({"width": width, "height": height, "bytes": len(raw_rgb)}, f)
            self.send_response(200)
            self._send_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", "15")
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')
            return
        if parsed.path == "/narrative/regenerate":
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            req = json.loads(raw)

            preset_name = req.get("preset", "chaos_vs_malice")
            preset = PRESETS.get(preset_name, PRESETS["chaos_vs_malice"])

            protag = (
                parse_ocean(req["protagonist_ocean"])
                if "protagonist_ocean" in req
                else preset["protagonist"]
            )
            antag = (
                parse_ocean(req["antagonist_ocean"])
                if "antagonist_ocean" in req
                else preset["antagonist"]
            )
            lam = float(req.get("lambda", 0.35))
            outcome_str = req.get("outcome")
            outcome = TerminalOutcome(outcome_str) if outcome_str else preset["outcome"]

            axioms = [
                WorldAxiom(
                    axiom_id=a.get("axiom_id", f"AX_{i+1:02d}"),
                    premise=a["premise"],
                    propagated_rules=a.get("propagated_rules", []),
                    contradicts_baseline_physics=bool(a.get("contradicts_baseline_physics", True)),
                )
                for i, a in enumerate(req.get("axioms", []))
            ]

            new_payload = build_scene_payload(
                scene_id=req.get("scene_id", "gcc_live_001"),
                protagonist=protag,
                antagonist=antag,
                illogicality_index=lam,
                axioms=axioms,
                forced_outcome=outcome,
            )
            hls_info = build_hls_stream(new_payload)
            new_payload["stream"]["hls_synthesized"] = hls_info
            self.store.update(new_payload)

            body = self.store.get_json_bytes()
            self.send_response(200)
            self._send_cors_headers()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self._send_cors_headers()
            self.end_headers()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generative Cinema Live Server")
    parser.add_argument("--serve", type=int, default=8080, help="Port to bind HTTP server (default: 8080)")
    parser.add_argument(
        "--preset",
        choices=list(PRESETS.keys()),
        default="chaos_vs_malice",
        help="Two-Axis conflict preset",
    )
    parser.add_argument(
        "--protagonist-ocean",
        type=str,
        default=None,
        help="Custom protagonist OCEAN vector as O,C,E,A,N (e.g. 0.65,0.12,0.70,0.35,0.30)",
    )
    parser.add_argument(
        "--antagonist-ocean",
        type=str,
        default=None,
        help="Custom antagonist OCEAN vector as O,C,E,A,N (e.g. 0.80,0.92,0.55,0.05,0.20)",
    )
    parser.add_argument(
        "--lambda",
        dest="illogicality_index",
        type=float,
        default=0.35,
        help="Axis 2 Illogicality Index Lambda in [0.0, 1.0]",
    )
    parser.add_argument(
        "--outcome",
        choices=[o.value for o in TerminalOutcome],
        default=None,
        help="Override terminal outcome",
    )
    parser.add_argument("--llm-url", type=str, default="http://127.0.0", help="Local LLM endpoint URL")
    parser.add_argument("--llm-model", type=str, default="llama3.2", help="Local LLM model name")
    parser.add_argument(
        "--axiom",
        action="append",
        default=[],
        help="Inject world axiom as 'PREMISE|RULE1;RULE2' (repeatable)",
    )
    args = parser.parse_args()
    os.environ["GC_LLM_URL"] = args.llm_url
    os.environ["GC_LLM_MODEL"] = args.llm_model

    preset = PRESETS[args.preset]
    protag = parse_ocean(args.protagonist_ocean) if args.protagonist_ocean else preset["protagonist"]
    antag = parse_ocean(args.antagonist_ocean) if args.antagonist_ocean else preset["antagonist"]
    outcome = TerminalOutcome(args.outcome) if args.outcome else preset["outcome"]

    axioms = []
    for idx, raw_ax in enumerate(args.axiom):
        if "|" in raw_ax:
            premise, rules_part = raw_ax.split("|", 1)
            rules = [r.strip() for r in rules_part.split(";") if r.strip()]
        else:
            premise = raw_ax.strip()
            rules = []
        axioms.append(
            WorldAxiom(
                axiom_id=f"AX_{idx+1:02d}",
                premise=premise.strip(),
                propagated_rules=rules,
                contradicts_baseline_physics=(args.illogicality_index > 0.0),
            )
        )

    initial_payload = build_scene_payload(
        scene_id=f"gcc_{args.preset}_001",
        protagonist=protag,
        antagonist=antag,
        illogicality_index=args.illogicality_index,
        axioms=axioms,
        forced_outcome=outcome,
        hls_manifest_url=f"http://localhost:{args.serve}/live/stream.m3u8",
    )

    initial_payload["stream"]["hls_synthesized"] = build_hls_stream(initial_payload)
    store = LiveSceneStore(initial_payload)
    store.update(initial_payload)
    GenerativeCinemaHandler.store = store
    rolling_hls = RollingHlsBroadcaster(store, output_dir="live", segment_sec=5, window_size=6)
    rolling_hls.start()

    ThreadingHTTPServer.allow_reuse_address = True
    server = ThreadingHTTPServer(("0.0.0.0", args.serve), GenerativeCinemaHandler)
    print(f"[GenerativeCinema] Serving live GET /scene.json on http://0.0.0:{server.server_address[1]}")
    print(f"[GenerativeCinema] Preset={args.preset} | Outcome={outcome.value} | Lambda={args.illogicality_index}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[GenerativeCinema] Shutting down server.")
        rolling_hls.stop()
        server.server_close()


if __name__ == "__main__":
    main()
