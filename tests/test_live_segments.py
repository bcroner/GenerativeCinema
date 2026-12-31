"""The live broadcast must keep going when the acts have a voice track, as they always do on a Mac.

    python3 -m unittest discover tests
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "server"))
import hls_synthesizer  # noqa: E402

PAYLOAD = {"narrative_matrix": {"axis_1_conflict": {"terminal_outcome": "LETHAL_ELIMINATION"}}}


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg is not installed")
class LiveSegments(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.addCleanup(setattr, hls_synthesizer, "_build_burnin_vf", hls_synthesizer._build_burnin_vf)
        hls_synthesizer._build_burnin_vf = lambda *a: "scale=320:180"  # captions are not what is tested here
        store = SimpleNamespace(_lock=threading.Lock(), _payload=PAYLOAD)
        self.live = hls_synthesizer.RollingHlsBroadcaster(store, output_dir=self.dir, segment_sec=1)

    def voices(self):
        for act in (1, 2, 3):
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=300:d=2:r=48000",
                            "-ac", "1", os.path.join(self.dir, f"act_{act}_voice.wav")], check=True)

    def loudest(self, segment, channel):
        out = subprocess.run(["ffmpeg", "-hide_banner", "-i", os.path.join(self.dir, segment), "-af",
                              f"pan=mono|c0={channel},volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
        return float(out.split("max_volume:")[1].split()[0])

    def test_voiced_segments_keep_coming(self):
        self.voices()
        names = [self.live.emit_next_segment() for _ in range(4)]
        self.assertEqual(names, [f"seg_{i:06d}.ts" for i in range(4)])
        playlist = Path(self.dir, "stream.m3u8").read_text()
        for n in names:
            self.assertIn(n, playlist)
            self.assertGreater(self.loudest(n, "FC"), -40)

    def test_each_act_is_heard_from_its_own_actor(self):
        self.voices()
        Path(self.dir, "spatial_state.json").write_text(json.dumps({"actors": {
            "protagonist": {"pan_x": -1, "depth_z": 1}, "antagonist": {"pan_x": 1, "depth_z": 1}}}))
        one, two = self.live.emit_next_segment(), self.live.emit_next_segment()
        self.assertGreater(self.loudest(one, "FL"), self.loudest(one, "FR") + 6)
        self.assertGreater(self.loudest(two, "FR"), self.loudest(two, "FL") + 6)

    def test_the_clock_runs_on_between_segments(self):
        for voiced in (False, True):
            if voiced:
                self.voices()
            starts = []
            for _ in range(3):
                seg = os.path.join(self.dir, self.live.emit_next_segment())
                starts.append(float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=start_time",
                                                    "-of", "csv=p=0", seg], capture_output=True, text=True).stdout.split()[0].strip(",")))
            self.assertAlmostEqual(starts[1] - starts[0], 1, delta=0.05)
            self.assertAlmostEqual(starts[2] - starts[1], 1, delta=0.05)

    def test_silent_segments_still_work(self):
        self.live.emit_next_segment()
        self.assertTrue(os.path.getsize(os.path.join(self.dir, "seg_000000.ts")) > 1000)


if __name__ == "__main__":
    unittest.main()
