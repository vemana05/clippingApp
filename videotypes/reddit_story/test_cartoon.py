import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from . import animate, cartoon, episodes


def fake_render(beats, starts, dest, log, place, painted):
    """Skip frame-by-frame drawing in timing tests."""
    (dest / "illustrations").mkdir(exist_ok=True)
    return dest / "illustrations/animation.mp4", [
        dict(move=m, image=f"illustrations/scene{i:04}.png", label=None)
        for i, m in enumerate(animate.plan(beats))
    ]


class CartoonTests(unittest.TestCase):
    def test_art_and_timing(self):
        for title, beats in episodes.EPISODES.items():
            with self.subTest(title=title), TemporaryDirectory() as tmp:
                dest = Path(tmp)
                cues = [(i * 2, text) for i, (_, text) in enumerate(beats)]
                with patch.object(animate, "render", fake_render):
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
        with TemporaryDirectory() as tmp, patch.object(animate, "render", fake_render):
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
        beats = [("porch", "The porch was empty."), ("phone", "I called home.")]
        items = [
            dict(image="Empty porch at night", actor="none"),
            dict(image="holding telephone", actor="lead"),
        ]
        with TemporaryDirectory() as tmp, patch.object(animate, "render", wraps=fake_render) as render:
            root = Path(tmp)
            inputs, motion = cartoon.scenes(
                beats,
                [(0, beats[0][1]), (3, beats[1][1])],
                6,
                root,
                lambda _: None,
                [0, 3],
                items,
            )
            self.assertTrue(render.call_args.args[5])
            self.assertEqual(inputs[-1].name, "animation.mp4")
            shots = json.loads((root / "storyboard.json").read_text())["shots"]
            self.assertEqual(shots[1]["shot_type"], "phone")
            self.assertEqual(shots[1]["picture"], "holding telephone")

    def test_threat_escalates(self):
        beats = [("woman", f"Line {i}.") for i in range(12)]
        moves = animate.plan(beats)
        self.assertEqual(moves[0], "lurk")
        self.assertEqual(moves[-1], "stare")
        self.assertTrue({"approach", "reach", "rise"} <= set(moves))
        self.assertIn("steps", animate.plan([("woman", "x"), ("lock", "Wet footprints on the floor."), ("woman", "y")]))
        self.assertEqual(animate.label_for("He came at 3:12am."), "3:12AM")
        self.assertEqual(animate.label_for("Rule four: never look."), "RULE FOUR")
        self.assertIsNone(animate.label_for("Nothing happened."))
        cues = animate.sound_cues(beats, [i * 4 for i in range(13)])
        self.assertIn("sting", [kind for _, kind, _ in cues])

    def test_animation_renders_frames(self):
        import cv2

        beats = [("woman", "It is 3:12."), ("hand", "A hand."), ("self", "It smiled.")]
        with TemporaryDirectory() as tmp:
            dest = Path(tmp)
            movie, stills = animate.render(beats, [0, 8, 16, 24], dest, lambda _: None, "apartment", False)
            video = cv2.VideoCapture(str(movie))
            self.assertEqual(int(video.get(cv2.CAP_PROP_FRAME_COUNT)), 24)
            self.assertEqual((video.get(3), video.get(4)), (1080, 1920))
            video.release()
            self.assertEqual(stills[0]["label"], "3:12")
            self.assertTrue(all((dest / s["image"]).is_file() for s in stills))
