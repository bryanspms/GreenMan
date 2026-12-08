from pathlib import Path

from animation_plugins._woodpecker import animate
from visitor_plugins import VisitorPlugin


PLUGIN = VisitorPlugin(
    name="woodpecker",
    start=animate,
    sounds={
        "peck": Path(__file__).resolve().parent / "audio" / "woodpecker-peck.wav"
    },
)
