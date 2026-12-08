from pathlib import Path

from animation_plugins._ants import animate
from visitor_plugins import VisitorPlugin


PLUGIN = VisitorPlugin(
    name="ants",
    start=animate,
    sounds={
        "march": Path(__file__).resolve().parent / "audio" / "ants-drum.wav"
    },
)
