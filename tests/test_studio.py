import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import make_episode as me
import sfx_engine as sfx
import studio_kit as sk


class TestSFXEngine(unittest.TestCase):
    def test_all_registered_cues_produce_signal(self):
        for name in ("cash_ding", "whoosh", "crash", "key_click", "chime"):
            buf = [0.0] * (sfx.SAMPLE_RATE * 1)
            ok = sfx.apply_sfx(buf, name, 0.1)
            self.assertTrue(ok, f"SFX cue failed: {name}")
            self.assertGreater(max(abs(x) for x in buf), 0.01, f"Silent cue: {name}")

    def test_unknown_cue_returns_false(self):
        buf = [0.0] * 100
        self.assertFalse(sfx.apply_sfx(buf, "does_not_exist", 0.0))

    def test_pulse_and_end_chord(self):
        buf = [0.0] * (sfx.SAMPLE_RATE * 3)
        sfx.add_cinematic_pulse(buf, 0.0, 2.0, shift_at_s=1.0)
        sfx.add_end_chord(buf, 1.8, dur_s=1.0)
        self.assertGreater(max(abs(x) for x in buf), 0.02)

    def test_wav_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            wav_path = Path(tmp) / "tone.wav"
            samples = [0.0, 0.25, -0.25, 0.5, -0.5]
            sfx.write_wav_mono(str(wav_path), samples)
            loaded, sr = sfx.read_wav_mono(str(wav_path))
            self.assertEqual(sr, sfx.SAMPLE_RATE)
            self.assertEqual(len(loaded), len(samples))
            for a, b in zip(samples, loaded):
                self.assertAlmostEqual(a, b, places=3)


class TestStudioKit(unittest.TestCase):
    def test_bundled_lilita_font_loads(self):
        f = sk.FONT_LILITA(48)
        self.assertTrue(hasattr(f, "path") and "LilitaOne-Regular.ttf" in str(f.path))

    def test_fit_cover_image_landscape_and_vertical(self):
        src = Image.new("RGB", (800, 450), (20, 40, 60))
        land = sk.fit_cover_image(src, 1920, 1080, focal_x=0.5, focal_y=0.5)
        vert = sk.fit_cover_image(src, 1080, 1920, focal_x=0.7, focal_y=0.4)
        self.assertEqual(land.size, (1920, 1080))
        self.assertEqual(vert.size, (1080, 1920))

    def test_ken_burns_with_punch_and_projection(self):
        src = Image.new("RGB", (2304, 1296), (12, 24, 36))
        frame, box = sk.ken_burns_with_punch(
            src, 0.5, (1.02, 1.10), ((0.0, 0.0), (0.01, -0.01)),
            1920, 1080, local_t=1.1, punch_at=1.0, punch_factor=1.10,
        )
        self.assertEqual(frame.size, (1920, 1080))
        sx, sy = sk.project_norm_to_screen(src.size, box, (0.5, 0.5), 1920, 1080)
        self.assertTrue(0 <= sx <= 1920 and 0 <= sy <= 1080)

    def test_shorts_caption_and_end_cards(self):
        img16 = sk.render_end_card(1.2, 1920, 1080, title="TEST", subtitle="Sub", handle="@test")
        img9 = sk.render_end_card(1.2, 1080, 1920, title="TEST", subtitle="Sub", handle="@test")
        self.assertEqual(img16.size, (1920, 1080))
        self.assertEqual(img9.size, (1080, 1920))

        d = ImageDraw.Draw(img9, "RGBA")
        sk.draw_shorts_caption(d, "ZERO DOLLARS", 1080, 1920, accent="#10B981", is_vertical=True)
        self.assertEqual(img9.size, (1080, 1920))


class TestMakeEpisode(unittest.TestCase):
    def test_load_demo_and_preview_timeline(self):
        ep = me.load_episode(str(ROOT / "episodes" / "demo.json"))
        self.assertEqual(len(ep["scenes"]), 4)
        timeline, end_start, total_dur, mix_path = me.build_timeline_and_audio(
            ep, str(ROOT / "audio"), preview_only=True
        )
        self.assertEqual(len(timeline), 4)
        self.assertGreater(total_dur, end_start)
        self.assertIsNone(mix_path)

    def test_cli_preview_only_both_formats(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "make_episode.py"),
                    str(ROOT / "episodes" / "demo.json"),
                    "--format",
                    "both",
                    "--preview-only",
                    "--out-dir",
                    tmp,
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            pngs = sorted(os.listdir(tmp))
            self.assertEqual(len(pngs), 10)
            self.assertIn("demo_16x9_s1_preview.png", pngs)
            self.assertIn("demo_9x16_endcard_preview.png", pngs)


if __name__ == "__main__":
    unittest.main()
