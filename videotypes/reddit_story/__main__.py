import argparse
from .studio import app, generate, output, uuid

parser=argparse.ArgumentParser(description="Local Reddit story studio")
parser.add_argument("--port",type=int,default=5051)
parser.add_argument("--story-file",type=argparse.FileType("r"))
parser.add_argument("--background")
parser.add_argument("--voice",choices=["Samantha","Daniel"],default="Samantha")
args=parser.parse_args()
if args.story_file:
    print(generate(dict(story=args.story_file.read(),voice=args.voice,background=args.background),output/uuid.uuid4().hex))
else:
    app.run(host="127.0.0.1",port=args.port)
