"""Animated Green Man face drawn on a Tkinter canvas."""

from __future__ import annotations

import math
import random
import time
import tkinter as tk
from collections.abc import Callable, Mapping
from datetime import date

FACE_WIDTH = 130
FACE_HEIGHT = 130
FACE_SCALE = (FACE_HEIGHT + 96) * 1.25 / FACE_HEIGHT
MOUTH_FRAME_MS = 33
EYE_FRAME_MS = 40
SLEEP_IDLE_SECONDS = 60.0
SLEEP_BLINK_COUNT = 3
SLEEP_BLINK_SECONDS = 1.2
SLEEP_YAWN_SECONDS = 2.4
SLEEP_Z_CYCLE_SECONDS = 2.4
MOUTH_SYNC_LATENCY_SECONDS = 0.08
EYE_HEIGHT = 7
WAITING_EYE_COLOR = "#ffd800"
RECORDING_EYE_COLOR = "#e02020"
GLASSES_COLOR = "#f4d28a"
GLASSES_WIDTH = 1.6
LOADING_RADIUS = 4.5
LOADING_RADIANS_PER_TICK = 0.25
WAITING_SWEEP = 4.5
WAITING_SWEEP_TICKS = 12
BLINK_LID_LEVELS = (0.55, 1.0, 1.0, 0.55)
NOSE_TWITCH_OFFSETS = (0.5, 1.0, 0.5, 0.0, -0.5, -1.0, -0.5, 0.0)
VISITOR_MIN_DELAY_MS = 60_000
VISITOR_MAX_DELAY_MS = 300_000
VISITOR_FRAME_MS = 50
VISITOR_FLIGHT_SECONDS = 5.0
BIRD_TWEET_START_SECONDS = 1.0
OWL_HOOT_START_SECONDS = 0.5
OWL_SIZE = 2.4
OWL_COLOR = "#8b6b4a"
OWL_WING_COLOR = "#6a4f35"
OWL_FACE_COLOR = "#eadfc4"
OWL_BELLY_COLOR = "#d8c49a"
WOODPECKER_FLIGHT_SECONDS = 2.0
WOODPECKER_PECK_SECONDS = 3.0
SPIDER_TRAVEL_SECONDS = 1.5
SPIDER_BUILD_SECONDS = 6.0
SPIDER_FALL_SECONDS = 2.0
ANT_COUNT = 20
ANT_SPACING = 6.0
ANT_TRAVEL_SECONDS = 16.0
VISITOR_LOOP_CHANCE = 0.25
VISITOR_TAG = "flying_visitor"
VISITOR_TYPES = ("bee", "fly", "moth", "butterfly", "bird", "owl", "woodpecker", "spider", "ants")
BIRD_COLORS = ("#2878d0", "#d53434", "#f0c832", "#202020", "#925d38")
SLEEP_HAT_BY_MONTH = {
    1: "party_hat",
    4: "bunny_ears",
    7: "uncle_sam_hat",
    10: "jack_o_lantern",
    11: "pilgrim_hat",
    12: "santa_hat",
}


class EyeLegend:
    """Small animated examples of the face's eye states."""

    def __init__(
        self, parent: tk.Misc, colors: Mapping[str, str], background: str
    ) -> None:
        self.frame = tk.Frame(parent, bg=background)
        self.frame.bind("<Destroy>", self._on_destroy, add="+")
        tk.Label(
            self.frame, text="Eye guide", font=("TkDefaultFont", 9, "bold"),
            fg=colors["text"], bg=background,
        ).pack(anchor=tk.W)
        self._pupils: dict[str, tuple[tk.Canvas, int]] = {}
        for key, label, fill in (
            ("loading", "Loading model", colors["green_selected"]),
            ("waiting", "Waiting for reply", WAITING_EYE_COLOR),
            ("recording", "Mic recording", RECORDING_EYE_COLOR),
            ("idle", "Idle", colors["green_selected"]),
            ("speaking", "Speaking", colors["green_selected"]),
            ("sleeping", "Sleeping", colors["green"]),
        ):
            row = tk.Frame(self.frame, bg=background)
            row.pack(anchor=tk.W)
            canvas = tk.Canvas(
                row, width=24, height=16, bg=background, highlightthickness=0
            )
            canvas.pack(side=tk.LEFT)
            canvas.create_oval(2, 4, 22, 12, fill=fill, outline=colors["text"])
            pupil = canvas.create_oval(9, 5, 15, 11, fill=colors["text"], outline="")
            if key == "sleeping":
                canvas.itemconfigure(pupil, state=tk.HIDDEN)
            elif key == "speaking":
                canvas.create_oval(
                    1, 2, 23, 14, fill="", outline=GLASSES_COLOR,
                    width=GLASSES_WIDTH, tags="reading_glasses",
                )
            self._pupils[key] = (canvas, pupil)
            tk.Label(
                row, text=label, font=("TkDefaultFont", 9),
                fg=colors["text"], bg=background,
            ).pack(side=tk.LEFT, padx=(4, 0))
        self._after: str | None = None
        self._enabled = False
        self._phase = 0
        self._waiting_x = 0.0
        self.set_animations(True)

    def set_animations(self, enabled: bool) -> None:
        if enabled == self._enabled:
            return
        self._enabled = enabled
        if enabled:
            self._tick()
        else:
            if self._after is not None:
                self.frame.after_cancel(self._after)
                self._after = None
            self._waiting_x = 0.0
            for key in ("loading", "waiting", "idle"):
                self._move_pupil(key, 0.0, 0.0)

    def _on_destroy(self, event: tk.Event) -> None:
        if event.widget is self.frame and self._after is not None:
            self.frame.after_cancel(self._after)
            self._after = None

    def _move_pupil(self, key: str, x: float, y: float) -> None:
        canvas, pupil = self._pupils[key]
        canvas.coords(pupil, 9 + x, 5 + y, 15 + x, 11 + y)

    def _tick(self) -> None:
        self._phase += 1
        angle = self._phase * LOADING_RADIANS_PER_TICK
        self._move_pupil("loading", 3 * math.cos(angle), 2 * math.sin(angle))
        direction = 1 if (self._phase // WAITING_SWEEP_TICKS) % 2 == 0 else -1
        self._waiting_x += (direction * 4 - self._waiting_x) * 0.35
        self._move_pupil("waiting", self._waiting_x, 0.0)
        self._move_pupil("idle", 2.5 * math.sin(self._phase / 24), 0.0)
        self._after = self.frame.after(EYE_FRAME_MS, self._tick)


class GreenManFace:
    """A leafy face whose eyes wander and whose mouth and brows follow speech."""

    def __init__(
        self,
        root: tk.Misc,
        parent: tk.Misc,
        colors: Mapping[str, str],
        background: str,
        on_woodpecker_peck: Callable[[], None] | None = None,
        on_woodpecker_stop: Callable[[], None] | None = None,
        on_bird_tweet: Callable[[], None] | None = None,
        on_bird_stop: Callable[[], None] | None = None,
        on_owl_hoot: Callable[[], None] | None = None,
        on_owl_stop: Callable[[], None] | None = None,
        on_bee_buzz: Callable[[], None] | None = None,
        on_bee_stop: Callable[[], None] | None = None,
        on_flutter: Callable[[], None] | None = None,
        on_flutter_stop: Callable[[], None] | None = None,
        on_ants_march: Callable[[], None] | None = None,
        on_ants_stop: Callable[[], None] | None = None,
        on_fly_buzz: Callable[[], None] | None = None,
        on_fly_stop: Callable[[], None] | None = None,
    ) -> None:
        self.root = root
        self.colors = colors
        self.background = background
        self._on_woodpecker_peck = on_woodpecker_peck
        self._on_woodpecker_stop = on_woodpecker_stop
        self._woodpecker_sound_active = False
        self._on_bird_tweet = on_bird_tweet
        self._on_bird_stop = on_bird_stop
        self._bird_sound_active = False
        self._on_owl_hoot = on_owl_hoot
        self._on_owl_stop = on_owl_stop
        self._owl_sound_active = False
        self._on_bee_buzz = on_bee_buzz
        self._on_bee_stop = on_bee_stop
        self._bee_sound_active = False
        self._on_flutter = on_flutter
        self._on_flutter_stop = on_flutter_stop
        self._flutter_sound_active = False
        self._on_ants_march = on_ants_march
        self._on_ants_stop = on_ants_stop
        self._ants_sound_active = False
        self._on_fly_buzz = on_fly_buzz
        self._on_fly_stop = on_fly_stop
        self._fly_sound_active = False
        self.canvas = tk.Canvas(
            parent,
            width=round(FACE_WIDTH * FACE_SCALE),
            height=round(FACE_HEIGHT * FACE_SCALE),
            highlightthickness=0,
            bg=background,
        )
        self.canvas.bind("<Destroy>", self._on_canvas_destroy, add="+")
        self.speaking = False
        self.waiting = False
        self.loading = False
        self.animations_enabled = True
        self.recording = False
        self.sleeping = False
        self._last_activity = time.monotonic()
        self._sleep_transition_started: float | None = None
        self._sleep_started = 0.0
        self._sleep_hat_month: int | None = None
        self._eyes: list[int] = []
        self.mouth_level = 0.0
        self._mouth_after: str | None = None
        self._mouth_tick: Callable[[], None] | None = None
        self._mouth_pause_started: float | None = None
        self._mouth_paused_seconds = 0.0
        self._eye_after: str | None = None
        self._visitor_after: str | None = None
        self._visitor_choices: list[str] = []
        self._nose_twitch_frame = len(NOSE_TWITCH_OFFSETS)
        self._pupils: list[tuple[int, float, float]] = []
        self._brows: list[tuple[int, float, float]] = []
        self._lids: list[tuple[int, float, float]] = []
        self._draw()
        self._sleep_zs = [
            self.canvas.create_text(
                0, 0, text="Z", fill=self.colors["text"],
                font=("TkDefaultFont", 10, "bold"), state=tk.HIDDEN,
            )
            for _ in range(3)
        ]
        self.canvas.scale("all", 0, 0, FACE_SCALE, FACE_SCALE)
        self._schedule_visitor()
        self._start_eye_animation()

    def _schedule_visitor(self) -> None:
        if self.animations_enabled and self._visitor_after is None:
            delay = round(random.uniform(VISITOR_MIN_DELAY_MS, VISITOR_MAX_DELAY_MS))
            self._visitor_after = self.root.after(delay, self._start_visitor)

    def show_next_visitor(self) -> None:
        """Start the next visitor now unless animations are off or one is active."""
        if not self.animations_enabled or self.canvas.find_withtag(VISITOR_TAG):
            return
        if self._visitor_after is not None:
            self.root.after_cancel(self._visitor_after)
            self._visitor_after = None
        self._start_visitor()

    def _start_visitor(self) -> None:
        self._visitor_after = None
        if not self.animations_enabled:
            return
        if not self._visitor_choices:
            self._visitor_choices = list(VISITOR_TYPES)
            random.shuffle(self._visitor_choices)
        visitor = self._visitor_choices.pop()
        if visitor == "woodpecker":
            self._start_woodpecker()
            return
        if visitor == "spider":
            self._start_spider()
            return
        if visitor == "ants":
            self._start_ants()
            return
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
                return
            elapsed = time.monotonic() - started
            if elapsed >= VISITOR_FLIGHT_SECONDS:
                self.canvas.delete(VISITOR_TAG)
                self._stop_bird_sound()
                self._stop_owl_sound()
                self._stop_bee_sound()
                self._stop_flutter_sound()
                self._stop_fly_sound()
                self._schedule_visitor()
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
            self._visitor_after = self.root.after(VISITOR_FRAME_MS, tick)

        tick()

    def _start_ants(self) -> None:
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
                return
            elapsed = max(0.0, time.monotonic() - started)
            if elapsed >= ANT_TRAVEL_SECONDS:
                canvas.delete(VISITOR_TAG)
                self._stop_ants_sound()
                self._schedule_visitor()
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
            self._visitor_after = self.root.after(VISITOR_FRAME_MS, tick)

        tick()

    def _start_spider(self) -> None:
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
                return
            elapsed = max(0.0, time.monotonic() - started)
            if elapsed >= duration:
                canvas.delete(VISITOR_TAG)
                self._schedule_visitor()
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
                self._visitor_after = self.root.after(VISITOR_FRAME_MS, tick)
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
            self._visitor_after = self.root.after(VISITOR_FRAME_MS, tick)

        tick()

    def _start_woodpecker(self) -> None:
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
                return
            elapsed = max(0.0, time.monotonic() - started)
            if elapsed >= duration:
                canvas.delete(VISITOR_TAG)
                self._stop_woodpecker_sound()
                self._schedule_visitor()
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
            self._visitor_after = self.root.after(VISITOR_FRAME_MS, tick)

        tick()

    def _stop_woodpecker_sound(self) -> None:
        if getattr(self, "_woodpecker_sound_active", False):
            self._woodpecker_sound_active = False
            if self._on_woodpecker_stop is not None:
                self._on_woodpecker_stop()

    def _stop_bird_sound(self) -> None:
        if getattr(self, "_bird_sound_active", False):
            self._bird_sound_active = False
            if self._on_bird_stop is not None:
                self._on_bird_stop()

    def _stop_owl_sound(self) -> None:
        if getattr(self, "_owl_sound_active", False):
            self._owl_sound_active = False
            if self._on_owl_stop is not None:
                self._on_owl_stop()

    def _stop_bee_sound(self) -> None:
        if getattr(self, "_bee_sound_active", False):
            self._bee_sound_active = False
            if self._on_bee_stop is not None:
                self._on_bee_stop()

    def _stop_flutter_sound(self) -> None:
        if getattr(self, "_flutter_sound_active", False):
            self._flutter_sound_active = False
            if self._on_flutter_stop is not None:
                self._on_flutter_stop()

    def _stop_ants_sound(self) -> None:
        if getattr(self, "_ants_sound_active", False):
            self._ants_sound_active = False
            if self._on_ants_stop is not None:
                self._on_ants_stop()

    def _stop_fly_sound(self) -> None:
        if getattr(self, "_fly_sound_active", False):
            self._fly_sound_active = False
            if self._on_fly_stop is not None:
                self._on_fly_stop()

    def _on_canvas_destroy(self, event: tk.Event) -> None:
        if event.widget is self.canvas:
            if self._visitor_after is not None:
                self.root.after_cancel(self._visitor_after)
                self._visitor_after = None
            self._stop_woodpecker_sound()
            self._stop_bird_sound()
            self._stop_owl_sound()
            self._stop_bee_sound()
            self._stop_flutter_sound()
            self._stop_ants_sound()
            self._stop_fly_sound()

    def start_speaking(
        self, envelope: list[float] | None, window_seconds: float = 0.04
    ) -> None:
        """Animate the mouth from an audio envelope, or flap it if none."""
        self.stop_speaking()
        if not self.animations_enabled:
            return
        self.note_activity()
        self.speaking = True
        self.canvas.itemconfigure("reading_glasses", state=tk.NORMAL)
        started_at = time.monotonic() + MOUTH_SYNC_LATENCY_SECONDS
        phase = 0
        brow_lifts = [0.0, 0.0]
        emphasis = [0.0, 0.0]
        ticks_until_emphasis = 15

        def tick() -> None:
            nonlocal phase, ticks_until_emphasis
            phase += 1
            if envelope is not None:
                index = int(
                    (time.monotonic() - started_at - self._mouth_paused_seconds)
                    / window_seconds
                )
                target = envelope[index] if 0 <= index < len(envelope) else 0.0
            else:
                target = 0.5 + 0.5 * math.sin(phase * 0.9)
            rate = 0.6 if target > self.mouth_level else 0.3
            self._set_mouth(self.mouth_level + (target - self.mouth_level) * rate)

            ticks_until_emphasis -= 1
            if ticks_until_emphasis <= 0 and target > 0.4:
                strength = random.uniform(0.5, 1.0)
                favored = random.randint(0, 1)
                emphasis[favored] = strength
                emphasis[1 - favored] = strength * random.uniform(0.3, 1.0)
                ticks_until_emphasis = random.randint(15, 45)
            for side in (0, 1):
                goal = min(1.0, 0.25 * target + emphasis[side])
                brow_lifts[side] += (goal - brow_lifts[side]) * 0.3
                emphasis[side] *= 0.88
            self._set_brows((brow_lifts[0], brow_lifts[1]))
            self._mouth_after = self.root.after(MOUTH_FRAME_MS, tick)

        self._mouth_tick = tick
        tick()

    def set_speech_paused(self, paused: bool) -> None:
        """Pause the mouth animation without losing its place in the envelope."""
        if not self.speaking or self._mouth_tick is None:
            return
        if paused and self._mouth_pause_started is None:
            self._mouth_pause_started = time.monotonic()
            if self._mouth_after is not None:
                self.root.after_cancel(self._mouth_after)
                self._mouth_after = None
            self._set_mouth(0.0)
            self._set_brows((0.0, 0.0))
        elif not paused and self._mouth_pause_started is not None:
            self._mouth_paused_seconds += time.monotonic() - self._mouth_pause_started
            self._mouth_pause_started = None
            self._mouth_tick()

    def set_waiting(self, waiting: bool) -> None:
        """Turn the eyes yellow and sweep them side to side while waiting."""
        if self.waiting != waiting:
            self.note_activity()
        self.waiting = waiting
        self._refresh_eye_color()

    def set_recording(self, recording: bool) -> None:
        """Turn the eyes red while the microphone is recording."""
        if self.recording != recording:
            self.note_activity()
        self.recording = recording
        self._refresh_eye_color()

    def set_animations(self, enabled: bool) -> None:
        """Show or hide all animation; a disabled face stays still and neutral."""
        if self.animations_enabled != enabled:
            self.note_activity()
        self.animations_enabled = enabled
        if not enabled:
            self._stop_woodpecker_sound()
            self._stop_bird_sound()
            self._stop_owl_sound()
            self._stop_bee_sound()
            self._stop_flutter_sound()
            self._stop_ants_sound()
            self._stop_fly_sound()
            if hasattr(self, "_visitor_after"):
                if self._visitor_after is not None:
                    self.root.after_cancel(self._visitor_after)
                    self._visitor_after = None
                self.canvas.delete(VISITOR_TAG)
            self.stop_speaking()
            self._set_lids(0.0)
            self._set_nose(0.0)
            self._nose_twitch_frame = len(NOSE_TWITCH_OFFSETS)
            for pupil, eye_x, eye_y in self._pupils:
                self._coords(pupil, eye_x - 2.5, eye_y - 3, eye_x + 2.5, eye_y + 3)
        elif hasattr(self, "_visitor_after"):
            self._schedule_visitor()
        self._refresh_eye_color()

    def _refresh_eye_color(self) -> None:
        if not self.animations_enabled:
            fill = self.colors["green_selected"]
        elif self.recording:
            fill = RECORDING_EYE_COLOR
        elif self.waiting:
            fill = WAITING_EYE_COLOR
        else:
            fill = self.colors["green_selected"]
        for eye in self._eyes:
            self.canvas.itemconfigure(eye, fill=fill)

    def set_loading(self, loading: bool) -> None:
        """Roll the pupils without blinking while a model loads."""
        if self.loading != loading:
            self.note_activity()
        self.loading = loading
        if loading:
            self._set_lids(0.0)

    def stop_speaking(self) -> None:
        if self.speaking:
            self.note_activity()
        if self._mouth_after is not None:
            self.root.after_cancel(self._mouth_after)
            self._mouth_after = None
        self.speaking = False
        self._mouth_tick = None
        self._mouth_pause_started = None
        self._mouth_paused_seconds = 0.0
        self.canvas.itemconfigure("reading_glasses", state=tk.HIDDEN)
        self._set_mouth(0.0)
        self._set_brows((0.0, 0.0))

    def note_activity(self) -> None:
        """Wake the face and restart the idle countdown."""
        self._last_activity = time.monotonic()
        if self._sleep_transition_started is not None:
            self._sleep_transition_started = None
            self._set_lids(0.0)
            self._set_mouth(0.0)
        if self.sleeping:
            self.sleeping = False
            self._set_lids(0.0)
            self.canvas.itemconfigure("sleep_hat", state=tk.HIDDEN)
            self._sleep_hat_month = None
            for item in self._sleep_zs:
                self.canvas.itemconfigure(item, state=tk.HIDDEN)

    def start_sleep_transition(self) -> None:
        """Start the normal idle-to-sleep animation when the face is available."""
        if (
            not self.animations_enabled
            or self.sleeping
            or self._sleep_transition_started is not None
            or self.loading or self.waiting or self.recording or self.speaking
        ):
            return
        self._sleep_transition_started = time.monotonic()
        self._set_nose(0.0)
        self._nose_twitch_frame = len(NOSE_TWITCH_OFFSETS)

    def _animate_sleep_transition(self, now: float) -> None:
        assert self._sleep_transition_started is not None
        elapsed = now - self._sleep_transition_started
        blink_duration = SLEEP_BLINK_COUNT * SLEEP_BLINK_SECONDS
        if elapsed < blink_duration:
            phase = (elapsed % SLEEP_BLINK_SECONDS) / SLEEP_BLINK_SECONDS
            self._set_lids((1.0 - math.cos(2 * math.pi * phase)) / 2)
        elif elapsed < blink_duration + SLEEP_YAWN_SECONDS:
            phase = (elapsed - blink_duration) / SLEEP_YAWN_SECONDS
            self._set_lids(0.5)
            self._set_mouth((1.0 - math.cos(2 * math.pi * phase)) / 2)
        else:
            self._sleep_transition_started = None
            self.sleeping = True
            self._sleep_started = now
            self._set_mouth(0.0)
            self._set_lids(1.0)
            self._animate_sleep(now)

    def _animate_sleep(self, now: float) -> None:
        month = date.today().month
        if month != self._sleep_hat_month:
            self.canvas.itemconfigure("sleep_hat", state=tk.HIDDEN)
            self.canvas.itemconfigure(
                SLEEP_HAT_BY_MONTH.get(month, "nightcap"), state=tk.NORMAL
            )
            self._sleep_hat_month = month
        for index, item in enumerate(self._sleep_zs):
            progress = (
                (now - self._sleep_started + index * SLEEP_Z_CYCLE_SECONDS / 3)
                % SLEEP_Z_CYCLE_SECONDS
            ) / SLEEP_Z_CYCLE_SECONDS
            self._coords(
                item,
                FACE_WIDTH / 2 + 13 + progress * 35,
                FACE_HEIGHT * 0.52 + 25 - progress * 39,
            )
            self.canvas.itemconfigure(item, state=tk.NORMAL)

    def _draw_leaf(
        self,
        base_x: float,
        base_y: float,
        angle_degrees: float,
        length: float,
        width: float,
        fill: str,
    ) -> None:
        angle = math.radians(angle_degrees)
        cos_a, sin_a = math.cos(angle), math.sin(angle)
        steps = 8
        side_a: list[tuple[float, float]] = []
        side_b: list[tuple[float, float]] = []
        for step in range(steps + 1):
            t = step / steps
            half = (
                width / 2 * math.sin(math.pi * t) * (1 + 0.25 * math.sin(6 * math.pi * t))
            )
            along = length * t
            side_a.append((along, half))
            side_b.append((along, -half))
        points: list[float] = []
        for along, across in side_a + side_b[::-1]:
            points.extend(
                (
                    base_x + along * cos_a - across * sin_a,
                    base_y + along * sin_a + across * cos_a,
                )
            )
        self.canvas.create_polygon(
            points, fill=fill, outline=self.background, smooth=True
        )
        self.canvas.create_line(
            base_x,
            base_y,
            base_x + length * 0.9 * cos_a,
            base_y + length * 0.9 * sin_a,
            fill=self.colors["green_selected"],
        )

    def _draw(self) -> None:
        canvas = self.canvas
        center_x, center_y = FACE_WIDTH / 2, FACE_HEIGHT * 0.52
        dark_green = self.colors["text"]
        green = self.colors["green"]
        light = self.colors["green_selected"]

        canvas.create_rectangle(
            center_x - 58, 0, center_x + 58, FACE_HEIGHT,
            fill="#755037", outline="", tags="tree_trunk",
        )
        for points, color, width in (
            ((10, 0, 14, 30, 11, 64, 15, 96, 12, 130), "#513729", 5),
            ((25, 0, 22, 24, 27, 55, 24, 88, 28, 130), "#5e3d2c", 4),
            ((41, 0, 37, 29, 42, 63, 39, 101, 43, 130), "#946849", 3),
            ((56, 0, 60, 32, 55, 62, 59, 94, 55, 130), "#5c3c2a", 5),
            ((75, 0, 72, 26, 77, 60, 73, 100, 77, 130), "#986b49", 3),
            ((91, 0, 95, 31, 90, 68, 94, 101, 90, 130), "#593a2a", 5),
            ((111, 0, 107, 28, 112, 62, 108, 99, 112, 130), "#946849", 3),
            ((120, 0, 117, 33, 121, 67, 117, 101, 120, 130), "#513729", 4),
        ):
            canvas.create_line(
                *points, fill=color, width=width, smooth=True, tags="tree_trunk"
            )
        for angle in range(0, 360, 30):
            self._draw_leaf(center_x, center_y, angle - 90, 58, 26, dark_green)
        for angle in range(15, 375, 30):
            self._draw_leaf(center_x, center_y, angle - 90, 44, 22, green)
        self._draw_leaf(center_x, center_y - 20, -90, 52, 20, dark_green)
        for sign in (-1, 1):
            canvas.create_line(
                center_x + sign * 36, center_y - 30,
                center_x + sign * 50, center_y - 44,
                center_x + sign * 58, center_y - 40,
                smooth=True, fill=dark_green, width=2,
            )
        for sign in (-1, 1):
            self._draw_leaf(
                center_x + sign * 6, center_y + 26, 90 + sign * 55, 34, 14, green
            )
            self._draw_leaf(
                center_x + sign * 10, center_y + 12, 90 + sign * 80, 30, 12, dark_green
            )
        canvas.create_oval(
            center_x - 24, center_y - 31, center_x + 27, center_y + 37,
            fill=dark_green, outline="",
        )
        canvas.create_oval(
            center_x - 25, center_y - 33, center_x + 25, center_y + 35,
            fill=dark_green, outline=dark_green,
        )
        shadow_rgb = canvas.winfo_rgb(dark_green)
        green_rgb = canvas.winfo_rgb(green)
        light_rgb = canvas.winfo_rgb(light)
        for step in range(32):
            t = step / 31
            if t < 0.35:
                start, end, blend = shadow_rgb, green_rgb, t / 0.35
            else:
                start, end, blend = green_rgb, light_rgb, (t - 0.35) * 0.30
            shade = "#%02x%02x%02x" % tuple(
                round((a + (b - a) * blend) / 257) for a, b in zip(start, end)
            )
            canvas.create_oval(
                center_x - 25 + 9 * t, center_y - 33 + 6 * t,
                center_x + 25 - 14 * t, center_y + 35 - 17 * t,
                fill=shade, outline="", tags="face_shading",
            )
        for sign in (-1, 1):
            canvas.create_line(
                center_x + sign * 12, center_y + 4,
                center_x + sign * 18, center_y + 8,
                center_x + sign * 18, center_y + 15,
                fill=green, width=1.5, smooth=True,
            )
        self._nose_item = canvas.create_polygon(
            center_x, center_y - 6,
            center_x - 5, center_y + 14,
            center_x - 8, center_y + 16,
            center_x, center_y + 18,
            center_x + 8, center_y + 16,
            center_x + 5, center_y + 14,
            fill=dark_green, outline="", smooth=False,
        )
        self._nose_highlight = canvas.create_polygon(
            center_x, center_y - 6,
            center_x - 4, center_y + 13,
            center_x - 5, center_y + 15,
            center_x, center_y + 16,
            center_x + 1, center_y + 14,
            fill=green, outline="",
        )
        for sign in (-1, 1):
            eye_x = center_x + sign * 11
            brow = canvas.create_line(
                eye_x - 9, center_y - 12,
                eye_x, center_y - 17,
                eye_x + 9, center_y - 12,
                smooth=True, fill=dark_green, width=3,
            )
            self._brows.append((brow, eye_x, center_y))
            self._eyes.append(
                canvas.create_oval(
                    eye_x - 7, center_y - 10, eye_x + 7, center_y - 3,
                    fill=light, outline=dark_green,
                )
            )
            pupil = canvas.create_oval(
                eye_x - 2.5, center_y - 9.5, eye_x + 2.5, center_y - 3.5,
                fill=dark_green, outline="",
            )
            self._pupils.append((pupil, eye_x, center_y - 6.5))
            lid = canvas.create_oval(
                0, 0, 0, 0, fill=green, outline=dark_green, state=tk.HIDDEN
            )
            self._lids.append((lid, eye_x, center_y - 10))
            self._draw_leaf(
                center_x + sign * 4, center_y + 24, 90 + sign * 90, 22, 9, dark_green
            )
        for sign in (-1, 1):
            eye_x = center_x + sign * 11
            canvas.create_oval(
                eye_x - 8.5, center_y - 11.5,
                eye_x + 8.5, center_y - 1.5,
                fill="", outline=GLASSES_COLOR, width=GLASSES_WIDTH,
                state=tk.HIDDEN, tags="reading_glasses",
            )
            canvas.create_line(
                eye_x + sign * 8.5, center_y - 7,
                eye_x + sign * 11, center_y - 8.5,
                fill=GLASSES_COLOR, width=GLASSES_WIDTH,
                state=tk.HIDDEN, tags="reading_glasses",
            )
        canvas.create_line(
            center_x - 2.5, center_y - 7,
            center_x, center_y - 8.5,
            center_x + 2.5, center_y - 7,
            fill=GLASSES_COLOR, width=GLASSES_WIDTH, smooth=True,
            state=tk.HIDDEN, tags="reading_glasses",
        )
        self._mouth_item = canvas.create_oval(
            0, 0, 0, 0, fill=dark_green, outline=light
        )
        self._set_mouth(0.0)
        canvas.create_polygon(
            39, 38, 42, 28, 48, 19, 57, 14, 68, 13,
            78, 16, 86, 22, 94, 24, 96, 29, 86, 29,
            77, 25, 83, 38,
            fill="#8cbd3c", outline="#28552e", width=1.5, smooth=True,
            state=tk.HIDDEN, tags=("sleep_hat", "nightcap"),
        )
        canvas.create_polygon(
            39, 36, 44, 34, 79, 34, 84, 36, 84, 40,
            79, 42, 44, 42, 39, 40,
            fill="#b9dd83", outline="#28552e", width=1.2, smooth=True,
            state=tk.HIDDEN, tags=("sleep_hat", "nightcap"),
        )
        for x, y, radius in (
            (96, 26, 5), (91, 24, 3.2), (92, 20, 3.2),
            (96, 19, 3.2), (100, 21, 3.2), (102, 25, 3.2),
            (101, 29, 3.2), (97, 32, 3.2), (93, 31, 3.2),
            (90, 28, 3.2),
        ):
            canvas.create_oval(
                x - radius, y - radius, x + radius, y + radius,
                fill="#d0ed9e", outline="", state=tk.HIDDEN,
                tags=("sleep_hat", "nightcap", "nightcap_pom"),
            )
        canvas.create_polygon(
            43, 35, 47, 7, 83, 7, 87, 35,
            fill="#171717", outline="#080808", width=1.2,
            state=tk.HIDDEN, tags=("sleep_hat", "pilgrim_hat"),
        )
        canvas.create_rectangle(
            43, 26, 87, 34, fill="#383838", outline="",
            state=tk.HIDDEN, tags=("sleep_hat", "pilgrim_hat"),
        )
        canvas.create_rectangle(
            60, 25, 70, 35, fill="", outline="#c0c0c0", width=2,
            state=tk.HIDDEN, tags=("sleep_hat", "pilgrim_hat", "pilgrim_buckle"),
        )
        canvas.create_polygon(
            32, 34, 98, 34, 95, 40, 35, 40,
            fill="#171717", outline="#080808", width=1.2,
            state=tk.HIDDEN, tags=("sleep_hat", "pilgrim_hat"),
        )
        def antler(side: int, *coordinates: float) -> None:
            points = [
                center_x + side * value if index % 2 == 0 else value
                for index, value in enumerate(coordinates)
            ]
            canvas.create_line(
                *points, fill="#80512f", width=3, capstyle=tk.ROUND,
                joinstyle=tk.ROUND, state=tk.HIDDEN,
                tags=("sleep_hat", "santa_hat", "reindeer_antlers"),
            )

        for side in (-1, 1):
            antler(side, 24, 35, 35, 25, 38, 12, 35, 5)
            antler(side, 35, 25, 45, 19, 47, 10)
            antler(side, 38, 16, 43, 12, 44, 6)
        canvas.create_polygon(
            39, 38, 42, 28, 48, 19, 57, 14, 68, 13,
            78, 16, 86, 22, 94, 24, 96, 29, 86, 29,
            77, 25, 83, 38,
            fill="#c92735", outline="#7f1821", width=1.5, smooth=True,
            state=tk.HIDDEN, tags=("sleep_hat", "santa_hat", "santa_red"),
        )
        canvas.create_polygon(
            39, 36, 44, 34, 79, 34, 84, 36, 84, 40,
            79, 42, 44, 42, 39, 40,
            fill="#faf8ef", outline="#d9d4c9", width=1.2, smooth=True,
            state=tk.HIDDEN, tags=("sleep_hat", "santa_hat"),
        )
        canvas.create_oval(
            90, 20, 102, 32, fill="#faf8ef", outline="#d9d4c9",
            state=tk.HIDDEN, tags=("sleep_hat", "santa_hat"),
        )
        canvas.create_polygon(
            43, 38, 65, 4, 87, 38, fill="#6c3aa4", outline="#45236d",
            width=1.2, state=tk.HIDDEN, tags=("sleep_hat", "party_hat"),
        )
        canvas.create_oval(
            62, 1, 68, 7, fill="#ffe175", outline="#ba8d21",
            state=tk.HIDDEN, tags=("sleep_hat", "party_hat"),
        )
        for x, y, color in (
            (65, 12, "#ffe175"), (60, 19, "#f5a4ce"),
            (69, 19, "#80d9e3"), (55, 27, "#80d9e3"),
            (65, 27, "#ffe175"), (75, 27, "#f5a4ce"),
            (51, 34, "#ffe175"), (59, 34, "#80d9e3"),
            (71, 34, "#f5a4ce"), (79, 34, "#ffe175"),
        ):
            canvas.create_oval(
                x - 1.5, y - 1.5, x + 1.5, y + 1.5, fill=color, outline="",
                state=tk.HIDDEN, tags=("sleep_hat", "party_hat", "party_sequin"),
            )
        canvas.create_line(
            43, 38, 87, 38, fill="#ffe175", width=2,
            state=tk.HIDDEN, tags=("sleep_hat", "party_hat"),
        )
        for left, right in ((40, 58), (72, 90)):
            canvas.create_oval(
                left, 3, right, 39, fill="#faf8ef", outline="#c9c1ba",
                width=1.2, state=tk.HIDDEN, tags=("sleep_hat", "bunny_ears"),
            )
            canvas.create_oval(
                left + 5, 9, right - 5, 32, fill="#efa3b6", outline="",
                state=tk.HIDDEN, tags=("sleep_hat", "bunny_ears"),
            )
        canvas.create_polygon(
            43, 35, 44, 5, 86, 5, 87, 35, fill="#faf8ef", outline="#a29c95",
            width=1.2, state=tk.HIDDEN, tags=("sleep_hat", "uncle_sam_hat"),
        )
        for left, right in ((45, 51), (58, 64), (71, 77), (84, 86)):
            canvas.create_rectangle(
                left, 6, right, 27, fill="#c92735", outline="",
                state=tk.HIDDEN, tags=("sleep_hat", "uncle_sam_hat"),
            )
        canvas.create_rectangle(
            43, 26, 87, 35, fill="#244b91", outline="",
            state=tk.HIDDEN, tags=("sleep_hat", "uncle_sam_hat"),
        )
        for x in (51, 65, 79):
            canvas.create_polygon(
                x, 27, x + 1, 29, x + 3, 29, x + 1.5, 31,
                x + 2, 33, x, 32, x - 2, 33, x - 1.5, 31,
                x - 3, 29, x - 1, 29,
                fill="#faf8ef", outline="", state=tk.HIDDEN,
                tags=("sleep_hat", "uncle_sam_hat"),
            )
        canvas.create_polygon(
            32, 34, 98, 34, 95, 40, 35, 40,
            fill="#faf8ef", outline="#a29c95", width=1.2,
            state=tk.HIDDEN, tags=("sleep_hat", "uncle_sam_hat"),
        )
        for side in (-1, 1):
            canvas.create_polygon(
                center_x + side * 24, 28,
                center_x + side * 31, 25,
                center_x + side * 39, 18,
                center_x + side * 43, 4,
                center_x + side * 44, 13,
                center_x + side * 42, 24,
                center_x + side * 35, 33,
                fill="#d42d35", outline="#861920", width=1.2, smooth=True,
                state=tk.HIDDEN, tags=("sleep_hat", "jack_o_lantern", "devil_horns"),
            )
        canvas.create_oval(
            35, 8, 95, 40, fill="#ec7a18", outline="#8a3c0d", width=1.5,
            state=tk.HIDDEN, tags=("sleep_hat", "jack_o_lantern"),
        )
        for points in (
            (53, 10, 43, 16, 42, 24, 43, 32, 53, 38),
            (59, 9, 52, 16, 50, 24, 52, 32, 59, 39),
            (65, 9, 62, 16, 61, 24, 62, 32, 65, 39),
            (71, 9, 78, 16, 80, 24, 78, 32, 71, 39),
            (77, 10, 87, 16, 88, 24, 87, 32, 77, 38),
        ):
            canvas.create_line(
                *points, fill="#b85410", width=1.2, smooth=True,
                state=tk.HIDDEN, tags=("sleep_hat", "jack_o_lantern", "jack_groove"),
            )
        canvas.create_polygon(
            61, 10, 62, 4, 69, 3, 68, 10, fill="#576c2c", outline="#39491a",
            state=tk.HIDDEN, tags=("sleep_hat", "jack_o_lantern"),
        )
        for points in ((49, 22, 55, 14, 61, 22), (69, 22, 75, 14, 81, 22)):
            canvas.create_polygon(
                *points, fill="#ffdb61", outline="#8a3c0d",
                state=tk.HIDDEN, tags=("sleep_hat", "jack_o_lantern", "jack_glow"),
            )
        canvas.create_polygon(
            46, 26, 51, 34, 79, 34, 84, 26, 77, 29, 72, 27,
            66, 30, 59, 27, 53, 29,
            fill="#54240b", outline="", state=tk.HIDDEN,
            tags=("sleep_hat", "jack_o_lantern", "jack_mouth"),
        )
        canvas.create_rectangle(
            63, 30, 67, 33, fill="#fff1c1", outline="",
            state=tk.HIDDEN, tags=("sleep_hat", "jack_o_lantern", "jack_candle"),
        )
        canvas.create_polygon(
            63, 29, 65, 24, 67, 29, 65, 31,
            fill="#ffdf4f", outline="", state=tk.HIDDEN,
            tags=("sleep_hat", "jack_o_lantern", "jack_candle"),
        )

    def _start_eye_animation(self) -> None:
        gaze = [0.0, 0.0]
        target = [0.0, 0.0]
        angle = [0.0]
        sweep_dir = [1]
        sweep_ticks = [WAITING_SWEEP_TICKS]
        ticks_until_shift = 20
        ticks_until_blink = random.randint(40, 100)
        ticks_until_twitch = random.randint(200, 400)
        blink_frame = len(BLINK_LID_LEVELS)

        def tick() -> None:
            nonlocal ticks_until_shift, ticks_until_blink, ticks_until_twitch, blink_frame
            if not self.animations_enabled:
                gaze[0] = gaze[1] = target[0] = target[1] = 0.0
                blink_frame = len(BLINK_LID_LEVELS)
                self._eye_after = self.root.after(EYE_FRAME_MS, tick)
                return
            now = time.monotonic()
            if (
                not self.sleeping
                and self._sleep_transition_started is None
                and not (self.loading or self.waiting or self.recording or self.speaking)
                and now - self._last_activity >= SLEEP_IDLE_SECONDS
            ):
                self.start_sleep_transition()
            if self._sleep_transition_started is not None:
                blink_frame = len(BLINK_LID_LEVELS) + 1
                self._animate_sleep_transition(now)
                self._eye_after = self.root.after(EYE_FRAME_MS, tick)
                return
            if self.sleeping:
                blink_frame = len(BLINK_LID_LEVELS) + 1
                self._animate_sleep(now)
                self._eye_after = self.root.after(EYE_FRAME_MS, tick)
                return
            ticks_until_shift -= 1
            ticks_until_twitch -= 1
            if (
                ticks_until_twitch <= 0
                and self._nose_twitch_frame >= len(NOSE_TWITCH_OFFSETS)
            ):
                self._nose_twitch_frame = 0
                ticks_until_twitch = random.randint(200, 400)
            if self._nose_twitch_frame < len(NOSE_TWITCH_OFFSETS):
                self._set_nose(NOSE_TWITCH_OFFSETS[self._nose_twitch_frame])
                self._nose_twitch_frame += 1
            if self.loading:
                blink_frame = len(BLINK_LID_LEVELS) + 1
            else:
                ticks_until_blink -= 1
                if ticks_until_blink <= 0 and blink_frame >= len(BLINK_LID_LEVELS):
                    blink_frame = 0
                    # Occasionally blink twice in quick succession.
                    ticks_until_blink = (
                        random.randint(5, 8)
                        if random.random() < 0.2
                        else random.randint(60, 160)
                    )
                if blink_frame < len(BLINK_LID_LEVELS):
                    self._set_lids(BLINK_LID_LEVELS[blink_frame])
                    blink_frame += 1
                elif blink_frame == len(BLINK_LID_LEVELS):
                    self._set_lids(0.0)
                    blink_frame += 1
            if self.loading:
                angle[0] += LOADING_RADIANS_PER_TICK
                target[0] = LOADING_RADIUS * math.cos(angle[0])
                target[1] = LOADING_RADIUS * math.sin(angle[0])
                ticks_until_shift = 20
            elif self.waiting:
                sweep_ticks[0] -= 1
                if sweep_ticks[0] <= 0:
                    sweep_dir[0] = -sweep_dir[0]
                    sweep_ticks[0] = WAITING_SWEEP_TICKS
                target[0] = sweep_dir[0] * WAITING_SWEEP
                target[1] = 0.0
                ticks_until_shift = 20
            elif self.speaking:
                target[0] = target[1] = 0.0
                ticks_until_shift = 20
            elif ticks_until_shift <= 0:
                target[0] = random.uniform(-3.5, 3.5)
                target[1] = random.uniform(-1.5, 1.5)
                ticks_until_shift = random.randint(25, 90)
            for axis in (0, 1):
                gaze[axis] += (target[axis] - gaze[axis]) * 0.35
            for pupil, eye_x, eye_y in self._pupils:
                x, y = eye_x + gaze[0], eye_y + gaze[1]
                self._coords(pupil, x - 2.5, y - 3, x + 2.5, y + 3)
            self._eye_after = self.root.after(EYE_FRAME_MS, tick)

        tick()

    def _coords(self, item: int, *points: float) -> None:
        """Move an item using unscaled design coordinates."""
        self.canvas.coords(item, *(point * FACE_SCALE for point in points))

    def _set_lids(self, closed: float) -> None:
        """Draw the eyelids over the eyes; 0 is open and 1 is fully closed."""
        for lid, eye_x, eye_top in self._lids:
            if closed <= 0:
                self.canvas.itemconfigure(lid, state=tk.HIDDEN)
                continue
            self._coords(
                lid,
                eye_x - 7, eye_top,
                eye_x + 7, eye_top + EYE_HEIGHT * closed,
            )
            self.canvas.itemconfigure(lid, state=tk.NORMAL)

    def _set_nose(self, offset: float) -> None:
        cx, cy = FACE_WIDTH / 2, FACE_HEIGHT * 0.52
        self._coords(
            self._nose_item,
            cx, cy - 6,
            cx - 5 + offset, cy + 14,
            cx - 8 + offset, cy + 16,
            cx + offset, cy + 18,
            cx + 8 + offset, cy + 16,
            cx + 5 + offset, cy + 14,
        )
        self._coords(
            self._nose_highlight,
            cx, cy - 6,
            cx - 4 + offset, cy + 13,
            cx - 5 + offset, cy + 15,
            cx + offset, cy + 16,
            cx + 1 + offset, cy + 14,
        )

    def _set_mouth(self, level: float) -> None:
        self.mouth_level = level
        cx, cy = FACE_WIDTH / 2, FACE_HEIGHT * 0.52 + 25
        half_width = 13 + 9 * level
        half_height = 2 + 15 * level
        self._coords(
            self._mouth_item,
            cx - half_width,
            cy - half_height,
            cx + half_width,
            cy + half_height,
        )

    def _set_brows(self, lifts: tuple[float, float]) -> None:
        """Raise each brow by 0-1 (left, right) and arch it as it lifts."""
        for (brow, eye_x, eye_y), lift in zip(self._brows, lifts):
            rise = 7 * lift
            self._coords(
                brow,
                eye_x - 9, eye_y - 12 - rise * 0.6,
                eye_x, eye_y - 17 - rise,
                eye_x + 9, eye_y - 12 - rise * 0.8,
            )
