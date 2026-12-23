import unittest
import xml.dom.minidom

from . import library as L
from . import shorts as S


class ShortTests(unittest.TestCase):
    def test_written_stories_fit_the_format(self):
        for story in S.STORIES:
            with self.subTest(story["title"]):
                self.assertEqual(S.check(dict(story)), [])

    def test_checks_catch_bad_stories(self):
        story = dict(S.STORIES[0], lines=list(S.STORIES[0]["lines"]))
        story["lines"][2] = "Later that night someone calls."
        self.assertIn("first_sign must start with 'At' and a time", S.check(story))
        self.assertIn("title already used", S.check(dict(S.STORIES[0]), {S.STORIES[0]["title"].casefold()}))

    def test_every_shot_draws_for_every_combination(self):
        for creature in L.CREATURES:
            for who in L.PROTECTORS:
                for entry in S.ENTRIES:
                    for twist in S.TWISTS:
                        story = dict(S.STORIES[0], creature=creature, who=who, entry=entry, twist=twist, twist_note="It was never me.")
                        for role in S.ORDER + ["card"]:
                            for u in (0.0, 0.5, 1.0):
                                svg = f'<svg xmlns="http://www.w3.org/2000/svg">{S.frame_svg(role, u, story, 3)}</svg>'
                                xml.dom.minidom.parseString(svg)

    def test_timeline_covers_every_frame_and_ends_on_card(self):
        beats = S.beats_of(S.STORIES[0])
        starts = [i * 90 for i in range(len(beats))] + [len(beats) * 90 + 75]
        plan = S.timeline(beats, starts, starts[-1])
        self.assertEqual([f for _, _, f in plan], list(range(starts[-1])))
        self.assertEqual(plan[-1][0], "card")
        self.assertEqual(sum(r == "card" for r, _, _ in plan), 69)
        self.assertEqual(plan[0][0], "hook")

    def test_sounds_land_inside_their_line(self):
        story = S.STORIES[2]
        beats = S.beats_of(story)
        starts = [i * 3.0 for i in range(len(beats) + 1)]
        cues = S.sound_cues(beats, starts, story)
        knocks = [t for t, kind, _ in cues if kind == "knock" and 15 <= t < 18]
        self.assertEqual(len(knocks), 4)  # step1 on the door entry: knock-knock, knock-knock
        self.assertTrue(all(0 <= t <= starts[-1] for t, _, _ in cues))

    def test_edits_change_only_their_section(self):
        story = S.STORIES[0]
        edited = S.apply(story, "knob", dict(add_sounds=["heart"], remove_sounds=["rattle"], pause_seconds=1.0, zoom=1.3, drawing="close"))
        self.assertNotIn("edits", story)  # the original is untouched
        beats = S.beats_of(edited)
        starts = [i * 3.0 for i in range(len(beats) + 1)]
        knob = S.ORDER.index("knob")
        cues = S.sound_cues(beats, starts, edited)
        inside = {k for t, k, _ in cues if starts[knob] <= t < starts[knob + 1]}
        self.assertIn("heart", inside)
        self.assertNotIn("rattle", inside)
        self.assertEqual(edited["edits"]["knob"]["pause"], 1.0)
        # The knob section now shows the close-up drawing; others keep theirs.
        self.assertEqual(S.frame_svg("knob", 0.5, edited)[:60] != S.frame_svg("knob", 0.5, story)[:60], True)
        self.assertEqual(S.frame_svg("grab", 0.5, edited), S.frame_svg("grab", 0.5, story))
        silent = S.apply(story, "grab", dict(silence=True))
        cues = S.sound_cues(S.beats_of(silent), starts, silent)
        grab = S.ORDER.index("grab")
        self.assertFalse([k for t, k, _ in cues if starts[grab] <= t < starts[grab + 1]])

    def test_edit_requests_are_read_without_the_writer(self):
        a = S._aspects("Grandpa should sound more scared, and add a heartbeat")
        self.assertTrue(a["sound"] and a["voice"])
        self.assertFalse(a["words"])
        self.assertTrue(S._aspects("longer pause before the knock")["pause"])
        self.assertTrue(S._aspects("make this line creepier")["words"])

    def test_quotes_go_to_the_character(self):
        parts = S.speakers("whisper", S.STORIES[1]["lines"][10], S.STORIES[1])
        self.assertEqual([p[1]["id"] for p in parts], ["mom", "narrator", "mom"])
        self.assertEqual(S.speakers("last", "“Found you.”", S.STORIES[0])[0][1]["id"], "creature")
        self.assertEqual(S.speakers("mimic", S.STORIES[0]["lines"][6], S.STORIES[0])[0][1]["id"], "grandpa_mimic")


if __name__ == "__main__":
    unittest.main()
