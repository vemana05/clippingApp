import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from . import cartoon, episodes


class CartoonTests(unittest.TestCase):
    def test_art_and_timing(self):
        for title, beats in episodes.EPISODES.items():
            with self.subTest(title=title), TemporaryDirectory() as tmp:
                dest = Path(tmp)
                cues = [(i * 2, text) for i, (_, text) in enumerate(beats)]
                with patch.object(
                    cartoon.resvg_py, "svg_to_bytes", return_value=b"test"
                ):
                    cartoon.scenes(beats, cues, len(beats) * 2, dest, lambda _: None)
                shots = json.loads((dest / "storyboard.json").read_text())["shots"]
                self.assertEqual(
                    [s["narration"] for s in shots], [line for _, line in beats]
                )
                self.assertTrue(all(s["frames"] == 60 for s in shots))

    def test_skip_completed_episode(self):
        with TemporaryDirectory() as tmp, patch.object(episodes, "render") as render:
            first, second, *_ = episodes.EPISODES
            folder = Path(tmp, "previous")
            folder.mkdir()
            (folder / "story.json").write_text(json.dumps({"title": first}))
            episodes.next_episode(Path(tmp, "new"), print)
            self.assertEqual(render.call_args.args[0], first)
            (folder / "story.mp4").touch()
            episodes.next_episode(Path(tmp, "new"), print)
            self.assertEqual(render.call_args.args[0], second)

    def test_cast_is_new_between_saved_stories(self):
        from .direction import cast_for, portrait

        with TemporaryDirectory() as tmp:
            seen = set()
            for i in range(20):
                d = Path(tmp, str(i))
                d.mkdir()
                ids = cast_for(d)
                self.assertEqual(len(set(ids)), 3)
                for n in ids:
                    self.assertNotIn(portrait(n), seen)
                    seen.add(portrait(n))
                (d / "storyboard.json").write_text(json.dumps(dict(cast_ids=ids)))

    def test_location_continuity(self):
        from .direction import stage, LOCATIONS, COMMON

        for place, keys in LOCATIONS.items():
            self.assertEqual(stage([(k, "") for k in keys.split()]), place)
            self.assertTrue(set((keys + " " + COMMON).split()) <= set(cartoon.drawings))

    def test_beats_override_estimated_scene_boundaries(self):
        with TemporaryDirectory() as tmp, patch.object(
            cartoon.resvg_py, "svg_to_bytes", return_value=b"test"
        ):
            dest = Path(tmp)
            cartoon.scenes(
                [("phone", "Hello."), ("panic", "Stay.")],
                [(0.2, "Hello."), (1.9, "Stay.")],
                6,
                dest,
                lambda _: None,
                [0, 2.5],
            )
            data = json.loads((dest / "storyboard.json").read_text())
            self.assertEqual(data["shots"][-1]["start_frame"], 75)
            self.assertEqual(sum(s["frames"] for s in data["shots"]), 180)

    def test_sound_effects_and_tail(self):
        import wave
        import numpy as np
        from .sound import soundtrack

        with TemporaryDirectory() as tmp:
            wav = Path(tmp) / "voice.wav"
            samples = np.zeros(24000 * 6, dtype="<i2")
            samples[600:60000] = 2500
            with wave.open(str(wav), "wb") as out:
                out.setparams((1, 2, 24000, 0, "NONE", ""))
                out.writeframes(samples.tobytes())
            effects = soundtrack(
                wav, [("earring", "Birds."), ("locker", "Listen.")], [0, 2]
            )
            self.assertIn("metal", [e["effect"] for e in effects])
            self.assertIn("door", [e["effect"] for e in effects])
            with wave.open(str(wav), "rb") as src:
                self.assertEqual(src.getnframes(), len(samples))
                self.assertEqual(
                    np.frombuffer(src.readframes(len(samples)), dtype="<i2")[-1], 0
                )

    def test_painted_original(self):
        from . import comfy

        beats = [("porch", "The porch was empty."), ("phone", "I called home.")]
        items = [
            dict(image="Empty porch at night", actor="none"),
            dict(image="holding telephone", actor="lead"),
        ]
        with TemporaryDirectory() as tmp, patch.object(comfy, "ensure"), patch.object(
            comfy, "draw"
        ) as draw:
            root = Path(tmp)
            _, motion = cartoon.scenes(
                beats,
                [(0, beats[0][1]), (3, beats[1][1])],
                6,
                root,
                lambda _: None,
                [0, 3],
                items,
            )
            self.assertEqual(draw.call_count, 2)
            self.assertTrue(draw.call_args.kwargs["painted"])
            self.assertIn("holding telephone", draw.call_args.args[0])
            self.assertIn("lanczos", motion)
            self.assertEqual(
                json.loads((root / "storyboard.json").read_text())["shots"][1][
                    "shot_type"
                ],
                "phone",
            )
