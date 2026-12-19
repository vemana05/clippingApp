"""One configurable public request per selection, up to three per local day."""
import json,re,threading,datetime,urllib.request
from . import ROOT
CACHE=ROOT/'state'/'stories'
LOCK=threading.Lock()
DEFAULT=['nosleep','LetsNotMeet','Glitch_in_the_Matrix','creepyencounters','AmItheAsshole','TIFU','relationship_advice']

def read_feed(sub):
    url=f'https://www.reddit.com/r/{sub}/top.json?t=day&limit=25'
    req=urllib.request.Request(url,headers={'User-Agent':'macOS:ClippingApp-StoryReader:1.0 (local story selection)'})
    with urllib.request.urlopen(req,timeout=12) as response:
        return [item['data'] for item in json.load(response)['data']['children']]

def clean(t):
    t=re.sub(r'https?://\S+|[\w.+-]+@[\w.-]+|(?<!\w)(?:@|/?u/)\w+|\+?\d[\d() .-]{8,}\d','[removed]',t)
    return ' '.join(t.split())

def find(sub):
    if not re.fullmatch('[A-Za-z0-9_]{2,32}',sub):raise ValueError('Enter a subreddit name.')
    with LOCK:
        day=CACHE/str(datetime.date.today())
        day.mkdir(parents=True,exist_ok=True)
        path=day/(sub.lower()+'.json')
        if not path.exists():
            if len(list(day.glob('*.json')))>=3:raise ValueError('Daily limit reached. Paste a story or try tomorrow.')
            path.write_text('null')
            try:posts=read_feed(sub)
            except (OSError,ValueError,KeyError):posts=None
            if posts is not None:
                results=[]
                for p in posts:
                    body=p.get('selftext','')
                    if p.get('over_18') or not 100<=len(body.split())<=1900 or len(body)>12000:continue
                    if not re.fullmatch('[a-z0-9]+',p.get('id','')):continue
                    results.append(dict(id=p['id'],title=clean(p['title']),story=clean(body),url='https://www.reddit.com/comments/'+p['id']))
                path.write_text(json.dumps(results))
        data=json.loads(path.read_text())
        if data is None:raise ValueError('Reddit feed unavailable today. Paste a story instead.')
        return [p for p in data if not (CACHE/('used-'+p['id'])).exists()]

def mark_used(key):
    if re.fullmatch('[a-z0-9]{3,20}',key):
        CACHE.mkdir(parents=True,exist_ok=True)
        (CACHE/('used-'+key)).touch()
