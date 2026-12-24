import copy
import json
import unittest

from . import films


class Films(unittest.TestCase):
    def setUp(self):
        self.story = films.load("seven-knots")

    def test_every_film_is_ready(self):
        for folder in films.STORIES.iterdir():
            if folder.is_dir() and not folder.name.startswith("_"):
                self.assertEqual(films.problems(films.load(folder.name)), [], folder.name)

    def test_check_catches_mistakes(self):
        bad = copy.deepcopy(self.story)
        bad["lines"][0]["shot"] = "nowhere"
        bad["lines"][1]["parts"] = [["nobody", "Hello."]]
        bad["lines"][2]["sfx"] = [[0, "kazoo", 1]]
        bad["lines"][3]["parts"] = [["narrator", "word " * 30]]
        text = "\n".join(films.problems(bad))
        for want in ("'nowhere' is not drawn", "no voice for 'nobody'", "'kazoo'", "30 words", "'border' is drawn but never used"):
            self.assertIn(want, text)

    def test_timing_covers_the_film(self):
        p = films.draft_props(self.story)
        s = p["sections"]
        self.assertEqual(s[0]["start"], 0)
        for a, b in zip(s, s[1:]):
            self.assertEqual(a["end"], b["start"])
        self.assertEqual(s[-1]["end"], p["cardStart"])
        self.assertEqual(" ".join(w for _, w in p["words"]), " ".join(films.said(x) for x in self.story["lines"] if x["parts"]))
        self.assertNotIn("narrator", {t["speaker"] for t in p["talk"]})

    def test_story_sounds_are_added(self):
        bank = films._bank_with("seven-knots", lambda rate: {"thump": [0]})(24000)
        self.assertTrue({"thump", "cry"} <= set(bank))


if __name__ == "__main__":
    unittest.main()
