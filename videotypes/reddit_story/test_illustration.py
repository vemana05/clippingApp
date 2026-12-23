import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from . import comfy, storyboard, illustrate

class IllustrationTests(unittest.TestCase):
    def test_director_cuts(self):
        cues=[(i/2,"word." if i%12==11 else "word") for i in range(48)]
        def choose(instruction,data,spec,release=False):
            return {k:values[0] for k,values in data['options'].items()}
        with patch.object(storyboard,'ask',side_effect=choose):
            shots=storyboard.beats(cues,24)
        self.assertEqual([s["frames"] for s in shots],[180]*4)
        self.assertEqual([s["start_frame"] for s in shots],[0,180,360,540])
        self.assertEqual(sum(len(s["narration"].split()) for s in shots),48)

    def test_short_story(self):
        self.assertEqual(storyboard.beats([(0,"hello")],1.25)[0]['frames'],38)

    def test_comfy_workflow(self):
        graph=comfy.workflow('cold house',15)
        self.assertEqual(graph['3']['inputs']['text'],'cold house')
        size=graph['5']['inputs']
        self.assertEqual(size['width']*16,size['height']*9)
        self.assertEqual(graph['6']['inputs']['seed'],15)
        self.assertEqual(graph['8']['class_type'],'PreviewImage')

    def test_queue(self):
        board={"shots":[dict(prompt=str(i),intensity="tense",start_frame=i*150,frames=150) for i in range(3)]}
        with tempfile.TemporaryDirectory() as d, patch.object(comfy,'ensure'), patch.object(comfy,'draw') as draw:
            inputs,filtergraph=illustrate.pictures(board,Path(d),lambda _:None)
            self.assertEqual(draw.call_count,3)
            self.assertIn("zoompan",filtergraph)
            self.assertIn("noise",filtergraph)
            saved=json.loads((Path(d)/"storyboard.json").read_text())
            self.assertEqual(saved["shots"][2]["image"],"illustrations/scene0002.png")

    def test_no_placeholder_on_failure(self):
        board={"shots":[dict(prompt='house',intensity='tense')]}
        with tempfile.TemporaryDirectory() as d, patch.object(comfy,'ensure'), patch.object(comfy,'draw',side_effect=storyboard.SceneError("offline")):
            with self.assertRaises(storyboard.SceneError):
                illustrate.pictures(board,Path(d),lambda _:None)
            self.assertFalse((Path(d)/'storyboard.json').exists())

    def test_long_story_covers_every_word(self):
        cues=[(i*.4,f"word{i}.") for i in range(500)]
        def director(instruction,data,fmt,release=False):
            if "options" in data:
                return {k:v[len(v)//2] for k,v in data['options'].items()}
            return dict(cast="woman in red",setting="forest",
                        **{k:dict(picture=v,subject="lamp",intensity="tense") for k,v in data.items() if k.startswith("shot_")})
        with patch.object(storyboard,"ask",side_effect=director):
            shots=storyboard.plan(cues,200,lambda _:None)["shots"]
        self.assertEqual(" ".join(x["narration"] for x in shots)," ".join(w for _,w in cues))
        self.assertEqual(sum(x["frames"] for x in shots),6000)
        for a,b in zip(shots,shots[1:]):
            self.assertEqual(a['start_frame']+a['frames'],b['start_frame'])
