from __future__ import annotations

import math
import random
import time
import tkinter as tk
from animation_plugins._shared import (
    BIRD_COLORS,
    BIRD_TWEET_START_SECONDS,
    FACE_SCALE,
    FACE_WIDTH,
    OWL_BELLY_COLOR,
    OWL_COLOR,
    OWL_FACE_COLOR,
    OWL_HOOT_START_SECONDS,
    OWL_SIZE,
    OWL_WING_COLOR,
    VISITOR_FLIGHT_SECONDS,
    VISITOR_FRAME_MS,
    VISITOR_LOOP_CHANCE,
)
from visitor_plugins import VISITOR_TAG, VisitorContext


def animate(context: VisitorContext, visitor: str) -> None:
    self = context._host
    direction = random.choice((-1, 1))
    height = random.uniform(35.0, 95.0)
    loop = visitor not in ("bird", "owl") and random.random() < VISITOR_LOOP_CHANCE
    started = time.monotonic()
    bird_like = visitor in ("bird", "owl")
    size = OWL_SIZE if visitor == "owl" else 1.0
    if bird_like:
        body_color = OWL_COLOR if visitor == "owl" else random.choice(BIRD_COLORS)
        wing_colors = (body_color, body_color)
        wing_a = self.canvas.create_polygon(
            0, 0, 0, 0, 0, 0, fill=body_color, outline="", tags=VISITOR_TAG
        )
        wing_b = self.canvas.create_polygon(
            0, 0, 0, 0, 0, 0, fill=body_color, outline="", tags=VISITOR_TAG
        )
    else:
        wing_colors = {
            "bee": ("#f6e5bb", "#f6e5bb"),
            "fly": ("#c5dae0", "#c5dae0"),
            "moth": ("#d7d4be", "#d7d4be"),
            "butterfly": ("#f080d0", "#69a9f5"),
        }[visitor]
        body_color = {
            "bee": "#e7b733",
            "fly": "#667078",
            "moth": "#8a7f6a",
            "butterfly": "#53315f",
        }[visitor]
        wing_a = self.canvas.create_oval(
            0, 0, 0, 0, fill=wing_colors[0], outline="", tags=VISITOR_TAG
        )
        wing_b = self.canvas.create_oval(
            0, 0, 0, 0, fill=wing_colors[1], outline="", tags=VISITOR_TAG
        )
    body = self.canvas.create_oval(
        0, 0, 0, 0, fill=body_color, outline=self.colors["text"], tags=VISITOR_TAG
    )
    stripe = self.canvas.create_line(
        0, 0, 0, 0, fill=self.colors["text"], width=2, tags=VISITOR_TAG
    )
    spots = (
        tuple(
            self.canvas.create_oval(
                0, 0, 0, 0, fill="#ffe76b", outline="", tags=VISITOR_TAG
            )
            for _ in range(2)
        )
        if visitor == "butterfly" else ()
    )
    if bird_like:
        tail = self.canvas.create_polygon(
            0, 0, 0, 0, 0, 0, fill=body_color, outline="", tags=VISITOR_TAG
        )
        head = self.canvas.create_oval(
            0, 0, 0, 0, fill=body_color, outline=self.colors["text"], tags=VISITOR_TAG
        )
        beak = self.canvas.create_polygon(
            0, 0, 0, 0, 0, 0, fill="#f3a229", outline="", tags=VISITOR_TAG
        )
        eye = self.canvas.create_oval(
            0, 0, 0, 0, fill="#f7d23e" if visitor == "owl" else "white",
            outline="", tags=VISITOR_TAG
        )
        self.canvas.itemconfigure(stripe, state=tk.HIDDEN)
        if visitor == "owl":
            for wing in (wing_a, wing_b):
                self.canvas.itemconfigure(
                    wing, fill=OWL_WING_COLOR, outline=self.colors["text"],
                )
            self.canvas.itemconfigure(tail, fill=OWL_WING_COLOR, smooth=True)
            self.canvas.itemconfigure(beak, fill="#c9962f")
            self.canvas.itemconfigure(eye, outline="#2b2113")

            def owl_part(kind: str, **options: object) -> int:
                create = (
                    self.canvas.create_polygon if kind == "polygon"
                    else self.canvas.create_oval
                )
                return create(0, 0, 0, 0, 0, 0, tags=VISITOR_TAG, **options) \
                    if kind == "polygon" else create(
                        0, 0, 0, 0, tags=VISITOR_TAG, **options
                    )

            owl_tufts = (
                owl_part("polygon", fill=OWL_COLOR, outline=self.colors["text"]),
                owl_part("polygon", fill=OWL_COLOR, outline=self.colors["text"]),
            )
            owl_belly = owl_part("oval", fill=OWL_BELLY_COLOR, outline="")
            owl_disc = owl_part("oval", fill=OWL_FACE_COLOR, outline="#b9a67c")
            owl_eye2 = owl_part("oval", fill="#f7d23e", outline="#2b2113")
            owl_pupils = (
                owl_part("oval", fill="#101010", outline=""),
                owl_part("oval", fill="#101010", outline=""),
            )
            for item in (
                *owl_tufts, head, owl_belly, owl_disc, eye, owl_eye2,
                *owl_pupils, beak,
            ):
                self.canvas.tag_raise(item)
    elif visitor == "fly":
        fly_legs = [
            self.canvas.create_line(
                0, 0, 0, 0, fill="#29343a", width=1,
                tags=(VISITOR_TAG, "fly"),
            )
            for _ in range(3)
        ]
        fly_head = self.canvas.create_oval(
            0, 0, 0, 0, fill="#38434a", outline="#29343a",
            tags=(VISITOR_TAG, "fly", "fly_head"),
        )
        fly_eyes = [
            self.canvas.create_oval(
                0, 0, 0, 0, fill="#b93232", outline="",
                tags=(VISITOR_TAG, "fly", "fly_eye"),
            )
            for _ in range(2)
        ]
    self.canvas.tag_raise(VISITOR_TAG)

    def tick() -> None:
        self._visitor_after = None
        if not self.animations_enabled:
            self.canvas.delete(VISITOR_TAG)
            self._stop_bird_sound()
            self._stop_owl_sound()
            self._stop_bee_sound()
            self._stop_flutter_sound()
            self._stop_fly_sound()
            context.finish()
            return
        elapsed = time.monotonic() - started
        if elapsed >= VISITOR_FLIGHT_SECONDS:
            self.canvas.delete(VISITOR_TAG)
            self._stop_bird_sound()
            self._stop_owl_sound()
            self._stop_bee_sound()
            self._stop_flutter_sound()
            self._stop_fly_sound()
            context.finish()
            return
        if (
            visitor == "bee" and not self._bee_sound_active
            and self._on_bee_buzz is not None
        ):
            self._bee_sound_active = True
            self._on_bee_buzz()
        if (
            visitor == "fly" and not self._fly_sound_active
            and self._on_fly_buzz is not None
        ):
            self._fly_sound_active = True
            self._on_fly_buzz()
        if (
            visitor in ("moth", "butterfly") and not self._flutter_sound_active
            and self._on_flutter is not None
        ):
            self._flutter_sound_active = True
            self._on_flutter()
        if (
            visitor == "bird" and elapsed >= BIRD_TWEET_START_SECONDS
            and not self._bird_sound_active and self._on_bird_tweet is not None
        ):
            self._bird_sound_active = True
            self._on_bird_tweet()
        if (
            visitor == "owl" and elapsed >= OWL_HOOT_START_SECONDS
            and not self._owl_sound_active and self._on_owl_hoot is not None
        ):
            self._owl_sound_active = True
            self._on_owl_hoot()
        progress = max(0.0, elapsed / VISITOR_FLIGHT_SECONDS)
        if loop:
            # Pause forward travel midway while completing a closed circle.
            travel = min(progress, 0.35) / 0.7 + max(progress - 0.65, 0.0) / 0.7
        else:
            travel = progress
        margin = 22.0 * size if bird_like else 8.0
        x = -margin + (FACE_WIDTH + 2 * margin) * (
            travel if direction > 0 else 1.0 - travel
        )
        y = height + 6.0 * math.sin(travel * math.tau * 2)
        if loop and 0.35 <= progress <= 0.65:
            angle = (progress - 0.35) / 0.3 * math.tau
            x += direction * 12.0 * math.sin(angle)
            y -= 12.0 * (1.0 - math.cos(angle))
        wing_height = 2.5 + 2.5 * abs(math.sin(elapsed * 24))

        def place(item: int, *coordinates: float) -> None:
            self.canvas.coords(item, *(value * FACE_SCALE for value in coordinates))

        if visitor == "owl":
            flap = math.sin(elapsed * 6)

            def owl_points(*coordinates: float) -> tuple[float, ...]:
                return tuple(
                    x + direction * value * size if index % 2 == 0
                    else y + value * size
                    for index, value in enumerate(coordinates)
                )

            tip = -9 * flap - 7
            place(wing_a, *owl_points(
                -2, -4, -9, tip - 2, -20, tip, -17, tip + 3, -19, tip + 6,
                -14, tip + 7, -15, tip + 11, -8, 3,
            ))
            place(wing_b, *owl_points(
                2, -4, 8, tip - 1, 17, tip + 2, 14, tip + 5, 16, tip + 8,
                11, tip + 9, 5, 3,
            ))
            place(tail, *owl_points(-7, -2, -13, -4, -14, 0, -13, 4, -7, 2))
            place(body, x - 8 * size, y - 6 * size, x + 8 * size, y + 6 * size)
            place(owl_belly, x - 5 * size, y - 3 * size, x + 5 * size, y + 5.5 * size)
            head_x = x + direction * 4 * size
            head_y = y - 7 * size
            place(head, head_x - 7 * size, head_y - 6 * size,
                  head_x + 7 * size, head_y + 6 * size)
            for tuft, side in zip(owl_tufts, (-1, 1)):
                place(tuft,
                      head_x + side * 6.5 * size, head_y - 2 * size,
                      head_x + side * 5.5 * size, head_y - 10 * size,
                      head_x + side * 2 * size, head_y - 5.5 * size)
            place(owl_disc, head_x - 6 * size, head_y - 4.5 * size,
                  head_x + 6 * size, head_y + 5.5 * size)
            for iris, pupil, side in zip((eye, owl_eye2), owl_pupils, (-1, 1)):
                eye_x = head_x + side * 2.8 * size
                place(iris, eye_x - 2.2 * size, head_y - 2.8 * size,
                      eye_x + 2.2 * size, head_y + 1.6 * size)
                place(pupil, eye_x - 0.9 * size, head_y - 1.4 * size,
                      eye_x + 0.9 * size, head_y + 0.6 * size)
            place(beak,
                  head_x - 1.1 * size, head_y + 1.2 * size,
                  head_x + 1.1 * size, head_y + 1.2 * size,
                  head_x, head_y + 4 * size)
        elif bird_like:
            flap = math.sin(elapsed * 10)

            def bird_points(*coordinates: float) -> tuple[float, ...]:
                return tuple(
                    x + direction * value * size if index % 2 == 0
                    else y + value * size
                    for index, value in enumerate(coordinates)
                )

            place(wing_a, *bird_points(-5, 0, -13, -5 - 9 * flap, 2, -3))
            place(wing_b, *bird_points(0, 0, 5, -6 - 9 * flap, 7, 0))
            place(body, x - 10 * size, y - 5 * size, x + 10 * size, y + 5 * size)
            place(tail, *bird_points(-8, -2, -18, -6, -15, 3))
            head_x = x + direction * 7 * size
            place(head, head_x - 4 * size, y - 7 * size,
                  head_x + 4 * size, y + 1 * size)
            place(beak, *bird_points(10, -5, 15, -3, 10, -1))
            eye_x = x + direction * 8 * size
            place(eye, eye_x - size, y - 5 * size, eye_x + size, y - 3 * size)
        elif visitor == "butterfly":
            place(wing_a, x - 7, y - wing_height - 2, x, y + 3)
            place(wing_b, x, y - wing_height - 2, x + 7, y + 3)
            place(spots[0], x - 5, y - wing_height / 2, x - 3, y - wing_height / 2 + 2)
            place(spots[1], x + 3, y - wing_height / 2, x + 5, y - wing_height / 2 + 2)
            place(body, x - 1.5, y - 4, x + 1.5, y + 4)
            place(stripe, x - 3, y - 7, x, y - 4, x + 3, y - 7)
        else:
            place(wing_a, x - 5, y - wing_height - 2, x, y + 1)
            place(wing_b, x, y - wing_height - 2, x + 5, y + 1)
            place(body, x - 4, y - 2, x + 4, y + 2)
            place(stripe, x, y - 2, x, y + 2)
            if visitor == "fly":
                for index, leg in enumerate(fly_legs):
                    leg_x = x + (index - 1) * 2
                    place(leg, leg_x, y + 1, leg_x - direction * 1.5, y + 4)
                head_x = x + direction * 3.5
                place(fly_head, head_x - 2, y - 2, head_x + 2, y + 2)
                for fly_eye, offset in zip(fly_eyes, (-0.9, 0.9)):
                    place(fly_eye, head_x - 0.8, y + offset - 0.6,
                          head_x + 0.8, y + offset + 0.6)
        context.after(VISITOR_FRAME_MS, tick)

    tick()
