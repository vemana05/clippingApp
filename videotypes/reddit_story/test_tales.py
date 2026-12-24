import json
import re
import unittest
from pathlib import Path

from . import shorts as S
from . import tales as T


class TaleTests(unittest.TestCase):
    def test_samples_pass_and_are_all_different(self):
        for n, tale in enumerate(T.TALES):
            with self.subTest(tale["title"]):
                self.assertEqual(T.check(tale, (), T.TALES[:n] + T.TALES[n + 1:]), [])
        self.assertEqual({t["format"] for t in T.TALES}, set(T.FORMATS) | {T.OPEN})

    def test_checks_catch_a_repeat_and_a_dull_story(self):
        tale = json.loads(json.dumps(T.TALES[0]))
        self.assertTrue(any("too close" in p for p in T.check(tale, (), [tale])))
        self.assertIn("title is missing, too long or already used", T.check(tale, {tale["title"]}))
        for scene in tale["scenes"]:
            scene.update(shot="bedroom")
        problems = T.check(tale)
        self.assertIn("use at least 8 different shots", problems)
        self.assertIn("scenes 1 and 2 use the same shot", problems)

    def test_every_shot_has_a_drawing(self):
        drawn = (Path(S.__file__).resolve().parents[2] / "horror-kit/src/quill/story/Story.tsx").read_text()
        for shot in T.SHOTS:
            self.assertTrue(f'case "{shot}"' in drawn or shot == "monster_face", shot)
        self.assertLessEqual({kind for _, fx in T.SHOTS.values() for _, kind, _ in fx}, set(S.SOUND_KINDS))

    def test_formats_rotate(self):
        # Every other story invents its own structure.
        self.assertEqual(T.next_format([]), T.OPEN)
        self.assertEqual(T.next_format([dict(format="nights"), dict(format=T.OPEN)]), T.OPEN)
        free = dict(format=T.OPEN)
        self.assertEqual(T.next_format([free] + [dict(format=f) for f in list(T.FORMATS)[1:]]), list(T.FORMATS)[0])
        self.assertNotIn(T.next_format([free] + [dict(format=f) for f in T.FORMATS]), list(T.FORMATS)[:4] + [T.OPEN])

    def test_open_stories_need_a_new_structure(self):
        sample = next(t for t in T.TALES if t["format"] == T.OPEN)
        self.assertEqual(T.check(sample), [])
        self.assertTrue(any("shape" in p for p in T.check(dict(sample, shape=""))))
        self.assertTrue(any("structure is too close" in p for p in T.check(dict(sample, title="Something Else"), (), [sample])))
        ask = T.brief(T.OPEN, [dict(sample, shape="A tour of a house given by its door.")], set())
        self.assertIn("Invent the structure yourself", ask)
        self.assertIn("A tour of a house given by its door.", ask)
        self.assertNotIn("Told by a kid", ask)
        self.assertIn("Told by a kid", T.brief("nights", [], set()))

    def test_open_story_from_the_writer_is_kept(self):
        sample = next(t for t in T.TALES if t["format"] == T.OPEN)
        old = T._claude, T._ask_claude, T.TALES
        T._claude, T._ask_claude = lambda: "claude", lambda p: sample
        T.TALES = [t for t in T.TALES if t is not sample]
        try:
            tale = T.write(lambda m: None, [], set())
        finally:
            T._claude, T._ask_claude, T.TALES = old
        self.assertEqual((tale["format"], tale["shape"]), (T.OPEN, sample["shape"]))

    def test_speakers_sounds_and_edits(self):
        tale = T.finish(next(t for t in T.TALES if t["title"] == "The Exchange Student"))
        ids = S.order_of(tale)
        said = {r: [p[1]["id"] for p in S.speakers(r, l, tale)] for r, l in zip(ids, tale["lines"])}
        self.assertEqual(said[ids[2]], ["creature"])
        self.assertEqual(said[ids[12]], ["kid"])
        beats = S.beats_of(tale)
        starts = [i * 3.0 for i in range(len(beats) + 1)]
        self.assertTrue(S.sound_cues(beats, starts, tale))
        edited = S.settle(S.apply(tale, ids[1], dict(line="He ducks and ducks and still hits his head.", drawing="hallway_monster", zoom=1.3)))
        self.assertEqual(edited["lines"][1], "He ducks and ducks and still hits his head.")
        self.assertEqual(T.shown(edited, ids[1]), "hallway_monster")
        self.assertEqual(S.order_of(edited), ids)
        self.assertTrue(all(re.fullmatch(r"s\d\d_[a-z_]+", r) for r in ids))

    def test_every_monster_has_its_own_voice(self):
        import numpy as np
        from . import monster_voice as M

        voices = set()
        for kind in T.MONSTERS:
            tale = T.finish(dict(T.TALES[0], creature=kind))
            last = S.order_of(tale)[-1]
            who = S.speakers(last, tale["lines"][-1], tale)[0][1]
            self.assertEqual(who["id"], "creature")
            self.assertTrue(who["hard"])
            self.assertIn(who["monster"], M.PRESETS)
            voices.add(who["monster"])
        self.assertEqual(len(voices), len(T.MONSTERS))
        t = np.arange(M.RATE) / M.RATE
        speech = np.sin(2 * np.pi * 180 * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t)) * 0.3
        for preset in M.PRESETS:
            sound, words = M.make(speech, [(0.0, "hello"), (0.5, "there")], preset, hard=True)
            self.assertTrue(np.isfinite(sound).all() and 0.2 < np.max(np.abs(sound)) <= 1)
            self.assertTrue(0 < words[0][0] < words[1][0] < len(sound) / M.RATE)

    def test_writer_reply_is_cleaned_and_checked(self):
        reply = json.loads(json.dumps(next(t for t in T.TALES if t["format"] == "rules")))
        reply["scenes"][2]["line"] = 'I say "goodnight" to the fridge.'
        reply["time"] = "late"
        tale = T._tidy(reply, "rules")
        self.assertIn("“goodnight”", tale["scenes"][2]["line"])
        self.assertEqual(tale["time"], "3:07")
        asked = []
        old = T._claude, T._ask_claude
        T._claude, T._ask_claude = lambda: "claude", lambda p: asked.append(p) or reply
        try:
            self.assertIsNone(T.write(lambda m: None, [], set()))  # a copy of a sample is refused three times
        finally:
            T._claude, T._ask_claude = old
        self.assertEqual(len(asked), 3)
        self.assertIn("too close", asked[1])


if __name__ == "__main__":
    unittest.main()
