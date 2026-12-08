from pathlib import Path

from animation_plugins._airborne import animate as animate_airborne
from visitor_plugins import VisitorContext, VisitorPlugin


def start(context: VisitorContext) -> None:
    animate_airborne(context, "bee")


PLUGIN = VisitorPlugin(
    name="bee",
    start=start,
    sounds={"buzz": Path(__file__).resolve().parent / "audio" / "bee-buzz.wav"},
)
