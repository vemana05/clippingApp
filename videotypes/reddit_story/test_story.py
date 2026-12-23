import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from . import feeds,short,studio

class StoryTests(unittest.TestCase):
    def test_feed(self):
        post=dict(id="abc123",title="A story",selftext="hello "*75)
        posts=[post,dict(post,id="nsfw",over_18=True),dict(post,id="small",selftext="ok"),
               dict(post,id="large",selftext="x "*2000)]
        with tempfile.TemporaryDirectory() as d, patch.object(feeds,"CACHE",Path(d)),patch.object(feeds,"read_feed",return_value=posts) as fetch:
            self.assertEqual([x["id"] for x in feeds.find("nosleep")],["abc123"])
            feeds.mark_used("abc123")
            self.assertEqual(feeds.find("nosleep"),[])
            fetch.assert_called_once()
            feeds.find('test2')
            feeds.find('test3')
            with self.assertRaises(ValueError): feeds.find('test4')

    def test_short(self):
        self.assertNotIn('alice',feeds.clean('u/alice sent alice@a.com'))

    def test_local_routes(self):
        client=studio.app.test_client()
        self.assertEqual(client.post('/find').status_code,403)
        self.assertEqual(client.get('/sample/no/0').status_code,404)
        self.assertEqual(client.post('/rewrite',headers={'X-Story':'1'}).status_code,404)

    def test_full_narration(self):
        from . import generate
        import json
        script="I heard it.  Twice.\n"+"Never again. "*60
        def render(*args,cwd):
            self.assertEqual(float(args[args.index("-t")+1]),72.4)
            (cwd/'finished.mp4').touch()
        with tempfile.TemporaryDirectory() as d, patch(__package__+'.narrate',return_value=([(.1,'test')],72.4)) as voice, patch(__package__+'.ffmpeg',side_effect=render):
            generate({'story':script,'style':'classic','rewrite':True},d,lambda _:None)
            voice.assert_called_once()
            self.assertEqual(voice.call_args.args[0],script)
            self.assertEqual(json.loads((Path(d)/'story.json').read_text())['script'],script)
            self.assertTrue((Path(d)/'story.mp4').exists())
