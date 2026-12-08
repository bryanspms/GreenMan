from __future__ import annotations

import math
import random
import time
import tkinter as tk
from animation_plugins._shared import (
    ANT_COUNT,
    ANT_SPACING,
    ANT_TRAVEL_SECONDS,
    FACE_HEIGHT,
    FACE_SCALE,
    FACE_WIDTH,
    VISITOR_FRAME_MS,
)
from visitor_plugins import VISITOR_TAG, VisitorContext


def animate(context: VisitorContext) -> None:
    self = context._host
    direction = random.choice((-1, 1))
    path_x = random.uniform(FACE_WIDTH / 2 - 7, FACE_WIDTH / 2 + 7)
    started = time.monotonic()
    canvas = self.canvas
    ants = []
    for _ in range(ANT_COUNT):
        legs = [
            canvas.create_line(
                0, 0, 0, 0, 0, 0, fill="#b68b5c", width=1,
                tags=(VISITOR_TAG, "ants"),
            )
            for _ in range(3)
        ]
        # Subpixel oval outlines can leave stale pixels when Tk redraws them.
        abdomen = canvas.create_oval(
            0, 0, 0, 0, fill="#1d100b", outline="#b68b5c", width=1,
            tags=(VISITOR_TAG, "ants", "ant_abdomen"),
        )
        thorax = canvas.create_oval(
            0, 0, 0, 0, fill="#1d100b", outline="#b68b5c", width=1,
            tags=(VISITOR_TAG, "ants"),
        )
        head = canvas.create_oval(
            0, 0, 0, 0, fill="#1d100b", outline="#b68b5c", width=1,
            tags=(VISITOR_TAG, "ants"),
        )
        antennae = canvas.create_line(
            0, 0, 0, 0, 0, 0, fill="#b68b5c", width=1,
            tags=(VISITOR_TAG, "ants"),
        )
        ants.append((legs, abdomen, thorax, head, antennae))
    canvas.tag_raise(VISITOR_TAG)
    margin = 6.0
    distance = FACE_HEIGHT + 2 * margin + (ANT_COUNT - 1) * ANT_SPACING
    start_y = -margin if direction > 0 else FACE_HEIGHT + margin

    def place(item: int, *coordinates: float) -> None:
        canvas.coords(item, *(value * FACE_SCALE for value in coordinates))

    def tick() -> None:
        self._visitor_after = None
        if not self.animations_enabled:
            canvas.delete(VISITOR_TAG)
            self._stop_ants_sound()
            context.finish()
            return
        elapsed = max(0.0, time.monotonic() - started)
        if elapsed >= ANT_TRAVEL_SECONDS:
            canvas.delete(VISITOR_TAG)
            self._stop_ants_sound()
            context.finish()
            return
        if not self._ants_sound_active and self._on_ants_march is not None:
            self._ants_sound_active = True
            self._on_ants_march()
        lead_y = start_y + direction * distance * elapsed / ANT_TRAVEL_SECONDS
        for index, (legs, abdomen, thorax, head, antennae) in enumerate(ants):
            y = lead_y - direction * index * ANT_SPACING
            x = path_x + 2.5 * math.sin(y / 16)
            stride = 0.4 * math.sin(elapsed * 16 + index * 0.8)
            for row, leg in enumerate(legs):
                offset = (row - 1) * 0.7
                step = stride if row % 2 == 0 else -stride
                place(leg, x - 2.2, y + offset + step, x, y + offset,
                      x + 2.2, y + offset - step)
            place(abdomen, x - 1.1, y - direction * 1.1 - 0.9,
                  x + 1.1, y - direction * 1.1 + 0.9)
            place(thorax, x - 0.8, y - 0.7, x + 0.8, y + 0.7)
            place(head, x - 0.7, y + direction * 1.2 - 0.65,
                  x + 0.7, y + direction * 1.2 + 0.65)
            place(antennae, x - 1.3, y + direction * 2.4,
                  x, y + direction * 1.6, x + 1.3, y + direction * 2.4)
        context.after(VISITOR_FRAME_MS, tick)

    tick()
