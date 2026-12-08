from __future__ import annotations

import math
import random
import time
import tkinter as tk
from animation_plugins._shared import (
    FACE_SCALE,
    FACE_WIDTH,
    VISITOR_FRAME_MS,
    WOODPECKER_FLIGHT_SECONDS,
    WOODPECKER_PECK_SECONDS,
)
from visitor_plugins import VISITOR_TAG, VisitorContext


def animate(context: VisitorContext) -> None:
    self = context._host
    direction = random.choice((-1, 1))
    started = time.monotonic()
    landing_x = 20 if direction > 0 else FACE_WIDTH - 20
    start_x = -18 if direction > 0 else FACE_WIDTH + 18
    end_x = FACE_WIDTH + 18 if direction > 0 else -18
    landing_y = 20.0
    duration = 2 * WOODPECKER_FLIGHT_SECONDS + WOODPECKER_PECK_SECONDS
    canvas = self.canvas
    wing_a = canvas.create_polygon(
        0, 0, 0, 0, 0, 0, fill="#252525", outline="", tags=VISITOR_TAG
    )
    wing_b = canvas.create_polygon(
        0, 0, 0, 0, 0, 0, fill="#e9e5d8", outline="", tags=VISITOR_TAG
    )
    body = canvas.create_oval(
        0, 0, 0, 0, fill="#252525", outline="",
        tags=(VISITOR_TAG, "woodpecker_body"),
    )
    tail = canvas.create_polygon(
        0, 0, 0, 0, 0, 0, fill="#252525", outline="", tags=VISITOR_TAG
    )
    breast = canvas.create_oval(
        0, 0, 0, 0, fill="#e9e5d8", outline="", tags=VISITOR_TAG
    )
    head = canvas.create_oval(
        0, 0, 0, 0, fill="#252525", outline="",
        tags=(VISITOR_TAG, "woodpecker_head"),
    )
    crest = canvas.create_polygon(
        0, 0, 0, 0, 0, 0, fill="#d3222a", outline="", tags=VISITOR_TAG
    )
    beak = canvas.create_polygon(
        0, 0, 0, 0, 0, 0, fill="#e6c785", outline="",
        tags=(VISITOR_TAG, "woodpecker_beak"),
    )
    eye = canvas.create_oval(
        0, 0, 0, 0, fill="white", outline="", tags=VISITOR_TAG
    )
    feet = canvas.create_line(
        0, 0, 0, 0, fill="#e6c785", width=1.5, tags=VISITOR_TAG
    )
    canvas.tag_raise(VISITOR_TAG)

    def tick() -> None:
        self._visitor_after = None
        if not self.animations_enabled:
            canvas.delete(VISITOR_TAG)
            self._stop_woodpecker_sound()
            context.finish()
            return
        elapsed = max(0.0, time.monotonic() - started)
        if elapsed >= duration:
            canvas.delete(VISITOR_TAG)
            self._stop_woodpecker_sound()
            context.finish()
            return
        flying = elapsed < WOODPECKER_FLIGHT_SECONDS or (
            elapsed >= WOODPECKER_FLIGHT_SECONDS + WOODPECKER_PECK_SECONDS
        )
        if not flying and not self._woodpecker_sound_active:
            if self._on_woodpecker_peck is not None:
                self._woodpecker_sound_active = True
                self._on_woodpecker_peck()
        elif flying:
            self._stop_woodpecker_sound()
        if elapsed < WOODPECKER_FLIGHT_SECONDS:
            progress = elapsed / WOODPECKER_FLIGHT_SECONDS
            x = start_x + (landing_x - start_x) * progress
        elif flying:
            progress = (
                elapsed - WOODPECKER_FLIGHT_SECONDS - WOODPECKER_PECK_SECONDS
            ) / WOODPECKER_FLIGHT_SECONDS
            x = landing_x + (end_x - landing_x) * progress
        else:
            progress = 0.0
            x = landing_x
        y = landing_y + (2 * math.sin(progress * math.pi) if flying else 0)
        peck = 0.0 if flying else 2.5 * (
            1 - math.cos((elapsed - WOODPECKER_FLIGHT_SECONDS) * math.tau * 3)
        ) / 2
        flap = math.sin(elapsed * 10) if flying else 0.0

        def place(item: int, *coordinates: float) -> None:
            canvas.coords(item, *(value * FACE_SCALE for value in coordinates))

        def points(*coordinates: float) -> tuple[float, ...]:
            return tuple(
                x + direction * value if index % 2 == 0 else y + value
                for index, value in enumerate(coordinates)
            )

        place(wing_a, *points(-4, 0, -11, -4 - 7 * flap, 2, -3))
        place(wing_b, *points(-4, 0, -9, -2 - 5 * flap, 0, -2))
        place(body, x - 7, y - 4, x + 7, y + 4)
        place(tail, *points(-6, 0, -13, 1, -12, 5))
        place(breast, x - 2, y + 1, x + 4, y + 3.5)
        place(head, x + direction * (5 + peck) - 3, y - 8,
              x + direction * (5 + peck) + 3, y - 2)
        place(crest, *points(2 + peck, -7, 4 + peck, -10, 8 + peck, -7))
        place(beak, *points(7 + peck, -6, 12 + peck, -5, 7 + peck, -4))
        place(eye, x + direction * (6 + peck) - 0.6, y - 6.5,
              x + direction * (6 + peck) + 0.6, y - 5.3)
        place(feet, *points(0, 3, 3, 6, 6, 4))
        canvas.itemconfigure(feet, state=tk.HIDDEN if flying else tk.NORMAL)
        context.after(VISITOR_FRAME_MS, tick)

    tick()
