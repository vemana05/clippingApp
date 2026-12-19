import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from . import feeds,short,studio

class StoryTests(unittest.TestCase):
    def test_feed(self):
        post=dict(id="abc123",title="A story",selftext="hello "*150)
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
        self.assertEqual(short.condense('One sentence.'),'One sentence.')
        self.assertLessEqual(short.LIMIT,44.9)
        self.assertNotIn('alice',feeds.clean('u/alice sent alice@a.com'))

    def test_local_routes(self):
        client=studio.app.test_client()
        self.assertEqual(client.post('/find').status_code,403)
        self.assertEqual(client.get('/sample/no/0').status_code,404)
        self.assertEqual(client.post('/rewrite',headers={'X-Story':'1'}).status_code,400)

    def test_overrun_cannot_publish(self):
        from . import generate
        with tempfile.TemporaryDirectory() as d, patch(__package__+'.narrate',return_value=([(.1,'test')],45.1)),patch.object(short,'condense',return_value='test') as edit:
            with self.assertRaisesRegex(ValueError,'Narration too long'):
                generate({'story':'a story'},d,lambda _:None)
            self.assertEqual(edit.call_count,4)
            self.assertFalse((Path(d)/'story.mp4').exists())
