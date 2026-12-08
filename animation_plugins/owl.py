from pathlib import Path

from animation_plugins._airborne import animate as animate_airborne
from visitor_plugins import VisitorContext, VisitorPlugin


def start(context: VisitorContext) -> None:
    animate_airborne(context, "owl")


PLUGIN = VisitorPlugin(
    name="owl",
    start=start,
    sounds={"hoot": Path(__file__).resolve().parent / "audio" / "owl-hoot.wav"},
)
