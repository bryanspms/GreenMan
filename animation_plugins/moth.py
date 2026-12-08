from animation_plugins._airborne import animate as animate_airborne
from visitor_plugins import VisitorContext, VisitorPlugin


def start(context: VisitorContext) -> None:
    animate_airborne(context, "moth")


PLUGIN = VisitorPlugin(name="moth", start=start)
