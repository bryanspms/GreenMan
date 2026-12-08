from __future__ import annotations

import math
import random
import time
import tkinter as tk
from animation_plugins._shared import (
    FACE_HEIGHT,
    FACE_SCALE,
    FACE_WIDTH,
    SPIDER_BUILD_SECONDS,
    SPIDER_FALL_SECONDS,
    SPIDER_TRAVEL_SECONDS,
    VISITOR_FRAME_MS,
)
from visitor_plugins import VISITOR_TAG, VisitorContext


def animate(context: VisitorContext) -> None:
    self = context._host
    side = random.choice((-1, 1))
    started = time.monotonic()
    center_x = 28 if side < 0 else FACE_WIDTH - 28
    center_y = 35.0
    outside_x = -8 if side < 0 else FACE_WIDTH + 8
    canvas = self.canvas
    paths: list[tuple[float, float, float, float, int | None]] = []
    angles = [index * math.tau / 8 for index in range(8)]

    def web_line(x1: float, y1: float, x2: float, y2: float) -> None:
        item = canvas.create_line(
            0, 0, 0, 0, fill="#f3edda", width=1,
            state=tk.HIDDEN, tags=(VISITOR_TAG, "spider_web"),
        )
        paths.append((x1, y1, x2, y2, item))

    for angle in angles:
        x = center_x + 16 * math.cos(angle)
        y = center_y + 16 * math.sin(angle)
        web_line(center_x, center_y, x, y)
        paths.append((x, y, center_x, center_y, None))
    for radius in (5, 10, 15):
        for index, angle in enumerate(angles):
            next_angle = angles[(index + 1) % len(angles)]
            web_line(
                center_x + radius * math.cos(angle),
                center_y + radius * math.sin(angle),
                center_x + radius * math.cos(next_angle),
                center_y + radius * math.sin(next_angle),
            )

    legs = [
        canvas.create_line(
            0, 0, 0, 0, 0, 0, fill="#211e27", width=1.2,
            tags=(VISITOR_TAG, "spider"),
        )
        for _ in range(8)
    ]
    body = canvas.create_oval(
        0, 0, 0, 0, fill="#45334d", outline="#211e27",
        tags=(VISITOR_TAG, "spider", "spider_body"),
    )
    head = canvas.create_oval(
        0, 0, 0, 0, fill="#45334d", outline="#211e27",
        tags=(VISITOR_TAG, "spider"),
    )
    eyes = [
        canvas.create_oval(
            0, 0, 0, 0, fill="#fff9ee", outline="",
            tags=(VISITOR_TAG, "spider"),
        )
        for _ in range(2)
    ]
    canvas.tag_raise("spider")
    departure = SPIDER_TRAVEL_SECONDS + SPIDER_BUILD_SECONDS
    fall_start = departure + SPIDER_TRAVEL_SECONDS
    duration = fall_start + SPIDER_FALL_SECONDS

    def tick() -> None:
        self._visitor_after = None
        if not self.animations_enabled:
            canvas.delete(VISITOR_TAG)
            context.finish()
            return
        elapsed = max(0.0, time.monotonic() - started)
        if elapsed >= duration:
            canvas.delete(VISITOR_TAG)
            context.finish()
            return
        build_progress = min(
            1.0, max(0.0, (elapsed - SPIDER_TRAVEL_SECONDS) / SPIDER_BUILD_SECONDS)
        ) * len(paths)
        fall_progress = (
            (elapsed - fall_start) / SPIDER_FALL_SECONDS
            if elapsed >= fall_start else 0.0
        )
        fall = fall_progress * (FACE_HEIGHT - center_y)
        if fall_progress < 0.25:
            stipple = ""
        elif fall_progress < 0.5:
            stipple = "gray75"
        elif fall_progress < 0.75:
            stipple = "gray50"
        else:
            stipple = "gray25"
        canvas.itemconfigure("spider_web", stipple=stipple)
        for index, (x1, y1, x2, y2, item) in enumerate(paths):
            if item is None:
                continue
            progress = min(1.0, max(0.0, build_progress - index))
            dissolve_at = 0.3 + 0.6 * ((index * 7) % len(paths)) / (len(paths) - 1)
            if progress == 0 or fall_progress >= dissolve_at:
                canvas.itemconfigure(item, state=tk.HIDDEN)
            else:
                canvas.coords(
                    item, x1 * FACE_SCALE, (y1 + fall) * FACE_SCALE,
                    (x1 + (x2 - x1) * progress) * FACE_SCALE,
                    (y1 + (y2 - y1) * progress + fall) * FACE_SCALE,
                )
                canvas.itemconfigure(item, state=tk.NORMAL)
        if elapsed < SPIDER_TRAVEL_SECONDS:
            progress = elapsed / SPIDER_TRAVEL_SECONDS
            x = outside_x + (center_x - outside_x) * progress
            y = center_y
        elif elapsed < departure:
            index = min(int(build_progress), len(paths) - 1)
            x1, y1, x2, y2, _ = paths[index]
            progress = build_progress - index
            x = x1 + (x2 - x1) * progress
            y = y1 + (y2 - y1) * progress
        elif elapsed < fall_start:
            progress = (elapsed - departure) / SPIDER_TRAVEL_SECONDS
            end_x, end_y = paths[-1][2:4]
            x = end_x + (outside_x - end_x) * progress
            y = end_y + (center_y - end_y) * progress
        else:
            canvas.itemconfigure("spider", state=tk.HIDDEN)
            context.after(VISITOR_FRAME_MS, tick)
            return

        stride = math.sin(elapsed * 16)
        for index, leg in enumerate(legs):
            sign = -1 if index < 4 else 1
            row = index % 4
            dy = (row - 1.5) * 1.5
            lift = stride if row % 2 == 0 else -stride
            canvas.coords(
                leg, x * FACE_SCALE, (y + dy / 2) * FACE_SCALE,
                (x + sign * 3.5) * FACE_SCALE, (y + dy - 1 + lift) * FACE_SCALE,
                (x + sign * 6) * FACE_SCALE, (y + dy + 1) * FACE_SCALE,
            )
        canvas.coords(body, (x - 3) * FACE_SCALE, (y - 3) * FACE_SCALE,
                      (x + 3) * FACE_SCALE, (y + 3) * FACE_SCALE)
        canvas.coords(head, (x - 2) * FACE_SCALE, (y - 4.5) * FACE_SCALE,
                      (x + 2) * FACE_SCALE, (y - 1) * FACE_SCALE)
        for eye, dx in zip(eyes, (-0.8, 0.8)):
            canvas.coords(
                eye, (x + dx - 0.4) * FACE_SCALE, (y - 3.7) * FACE_SCALE,
                (x + dx + 0.4) * FACE_SCALE, (y - 2.9) * FACE_SCALE,
            )
        context.after(VISITOR_FRAME_MS, tick)

    tick()
