from __future__ import annotations
from pathlib import Path

import math
import time
from animation_plugins._shared import (
    FACE_HEIGHT,
    FACE_SCALE,
    FACE_WIDTH,
    VISITOR_FRAME_MS,
)
from visitor_plugins import VISITOR_TAG, VisitorContext, VisitorPlugin

SQUIRREL_DURATION_SECONDS = 5.0
ZIGZAG_CYCLES = 4.0
ZIGZAG_AMPLITUDE = 11.0


def animate(context: VisitorContext) -> None:
    self = context._host
    canvas = self.canvas
    started = time.monotonic()

    # Right-side climbing lane along the edge of the face/tree
    lane_x = FACE_WIDTH - 16.0
    start_y = FACE_HEIGHT + 12.0
    end_y = -14.0

    # Build squirrel parts on the Tkinter canvas using VISITOR_TAG
    tail = canvas.create_polygon(
        0, 0, 0, 0, 0, 0, 0, 0, fill="#6b4423", outline=self.colors["text"],
        width=1.1, smooth=True, tags=(VISITOR_TAG, "squirrel"),
    )
    back_leg = canvas.create_line(
        0, 0, 0, 0, fill="#5a381c", width=1.6, tags=(VISITOR_TAG, "squirrel"),
    )
    front_leg = canvas.create_line(
        0, 0, 0, 0, fill="#5a381c", width=1.6, tags=(VISITOR_TAG, "squirrel"),
    )
    body = canvas.create_oval(
        0, 0, 0, 0, fill="#8b5a2b", outline=self.colors["text"], width=1.2,
        tags=(VISITOR_TAG, "squirrel"),
    )
    belly = canvas.create_oval(
        0, 0, 0, 0, fill="#d8b484", outline="",
        tags=(VISITOR_TAG, "squirrel"),
    )
    head = canvas.create_oval(
        0, 0, 0, 0, fill="#8b5a2b", outline=self.colors["text"], width=1.2,
        tags=(VISITOR_TAG, "squirrel"),
    )
    ear_left = canvas.create_polygon(
        0, 0, 0, 0, 0, 0, fill="#8b5a2b", outline=self.colors["text"], width=1.0,
        tags=(VISITOR_TAG, "squirrel"),
    )
    ear_right = canvas.create_polygon(
        0, 0, 0, 0, 0, 0, fill="#8b5a2b", outline=self.colors["text"], width=1.0,
        tags=(VISITOR_TAG, "squirrel"),
    )
    eye = canvas.create_oval(
        0, 0, 0, 0, fill="#111111", outline="",
        tags=(VISITOR_TAG, "squirrel"),
    )
    canvas.tag_raise(VISITOR_TAG)

    def place(item: int, *coordinates: float) -> None:
        canvas.coords(item, *(value * FACE_SCALE for value in coordinates))

    def cleanup() -> None:
        canvas.delete(VISITOR_TAG)
        context.finish()

    def tick() -> None:
        self._visitor_after = None
        if not self.animations_enabled:
            cleanup()
            return

        elapsed = max(0.0, time.monotonic() - started)
        if elapsed >= SQUIRREL_DURATION_SECONDS:
            cleanup()
            return

        progress = min(1.0, elapsed / SQUIRREL_DURATION_SECONDS)

        # Triangle-wave zig-zag horizontally along the right side while climbing upward
        phase = progress * ZIGZAG_CYCLES
        tri = 1.0 - abs((phase % 2.0) - 1.0)  # 0 -> 1 -> 0 per full zig-zag cycle
        zigzag_offset = (tri * 2.0 - 1.0) * ZIGZAG_AMPLITUDE

        # Horizontal tilt follows whether the squirrel is zigging left or zagging right
        dir_x = 1.0 if ((phase % 2.0) < 1.0) else -1.0

        x = min(FACE_WIDTH - 6.0, lane_x + zigzag_offset)
        y = start_y + (end_y - start_y) * progress

        scurry = math.sin(elapsed * 26.0)
        tail_sway = math.cos(elapsed * 14.0) * 3.5

        # Bushy curved tail arching out and slightly trailing downward
        place(
            tail,
            x - dir_x * 2.0, y + 3.5,
            x - dir_x * 9.5 + tail_sway, y + 4.5,
            x - dir_x * 11.5 + tail_sway, y - 3.5,
            x - dir_x * 5.0, y - 5.5,
        )

        # Scrambling legs while climbing up
        place(
            back_leg,
            x - 2.5, y + 2.5,
            x - 5.5, y + 4.5 + scurry * 2.2,
        )
        place(
            front_leg,
            x + 2.5, y - 1.5,
            x + 5.5, y - 3.5 - scurry * 2.2,
        )

        # Torso & belly
        place(body, x - 4.5, y - 5.5, x + 4.5, y + 5.5)
        place(belly, x - 2.2, y - 3.0, x + 2.2, y + 3.5)

        # Head & pointed ears aimed upward along the climb
        head_y = y - 6.5
        place(head, x - 3.8, head_y - 3.8, x + 3.8, head_y + 3.5)
        place(
            ear_left,
            x - 3.2, head_y - 2.5,
            x - 4.2, head_y - 7.2,
            x - 0.8, head_y - 3.5,
        )
        place(
            ear_right,
            x + 0.8, head_y - 3.5,
            x + 4.2, head_y - 7.2,
            x + 3.2, head_y - 2.5,
        )
        place(eye, x + dir_x * 1.4 - 0.8, head_y - 1.4, x + dir_x * 1.4 + 0.8, head_y + 0.2)

        if not context.sound_active:
                    context.play_sound("chatter")
                    
        context.after(VISITOR_FRAME_MS, tick)

    tick()


PLUGIN = VisitorPlugin(
    name="visitoranimation",
    start=animate,
    sounds={"chatter": Path(__file__).resolve().parent / "audio" / "squirrel-chatter.wav"},
)