"""
Channel finder: checks your approved YouTube channels every day for new
videos, scores them, picks the best few, and queues them for clipping
through the app's normal pipeline. Clips land in Review; nothing goes to
TikTok automatically. See channel_finder/README.md.

The web server wires it up with three calls:
    app.register_blueprint(channel_finder.blueprint)
    channel_finder.configure(clip_one=..., is_busy=...)
    channel_finder.start()        # background threads: daily check + queue
"""
from .runner import configure, start  # noqa: F401
from .web import blueprint  # noqa: F401
