from pathlib import Path

from animation_plugins._airborne import animate as animate_airborne
from visitor_plugins import VisitorContext, VisitorPlugin


def start(context: VisitorContext) -> None:
    animate_airborne(context, "butterfly")


PLUGIN = VisitorPlugin(
    name="butterfly",
    start=start,
    sounds={"flutter": Path(__file__).resolve().parent / "audio" / "flutter.wav"},
)
