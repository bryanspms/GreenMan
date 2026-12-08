from pathlib import Path

from animation_plugins._airborne import animate as animate_airborne
from visitor_plugins import VisitorContext, VisitorPlugin


def start(context: VisitorContext) -> None:
    animate_airborne(context, "bird")


PLUGIN = VisitorPlugin(
    name="bird",
    start=start,
    sounds={
        f"tweet_{number}": (
            Path(__file__).resolve().parent
            / "audio"
            / f"bird-tweet-{number}.wav"
        )
        for number in range(1, 6)
    },
)
