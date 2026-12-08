"""Plugin API and discovery for Green Man's flying-visitor animations."""

from __future__ import annotations

import importlib.util
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from collections.abc import Callable, Mapping
from typing import Protocol

import tkinter as tk

VISITOR_TAG = "flying_visitor"


class VisitorHost(Protocol):
    root: tk.Misc
    canvas: tk.Canvas
    colors: Mapping[str, str]
    scale: float
    animations_enabled: bool
    _visitor_after: str | None
    _ants_sound_active: bool
    _bee_sound_active: bool
    _bird_sound_active: bool
    _fly_sound_active: bool
    _flutter_sound_active: bool
    _owl_sound_active: bool
    _woodpecker_sound_active: bool
    _on_ants_march: Callable[[], None] | None
    _on_bee_buzz: Callable[[], None] | None
    _on_bird_tweet: Callable[[], None] | None
    _on_fly_buzz: Callable[[], None] | None
    _on_flutter: Callable[[], None] | None
    _on_owl_hoot: Callable[[], None] | None
    _on_woodpecker_peck: Callable[[], None] | None

    def _stop_ants_sound(self) -> None: ...

    def _stop_bee_sound(self) -> None: ...

    def _stop_bird_sound(self) -> None: ...

    def _stop_fly_sound(self) -> None: ...

    def _stop_flutter_sound(self) -> None: ...

    def _stop_owl_sound(self) -> None: ...

    def _stop_woodpecker_sound(self) -> None: ...


@dataclass(frozen=True)
class VisitorPlugin:
    """A visitor animation plugin loaded by Green Man."""

    name: str
    start: Callable[[VisitorContext], None]


class VisitorContext:
    """Canvas and lifecycle helpers available to a visitor plugin."""

    def __init__(
        self,
        host: VisitorHost,
        on_finish: Callable[[], None],
    ) -> None:
        self._host = host
        self.root = host.root
        self.canvas = host.canvas
        self.colors = host.colors
        self.scale = host.scale
        self.tag = VISITOR_TAG
        self._on_finish = on_finish
        self._after_ids: set[str] = set()
        self._finished = False
        self._is_enabled = lambda: host.animations_enabled

    @property
    def enabled(self) -> bool:
        return self._is_enabled()

    def after(self, delay_ms: int, callback: Callable[[], None]) -> str:
        if self._finished:
            raise RuntimeError("Cannot schedule work for a finished visitor plugin")

        def run() -> None:
            self._after_ids.discard(after_id)
            if self._host._visitor_after == after_id:
                self._host._visitor_after = None
            callback()

        after_id = self.root.after(delay_ms, run)
        self._after_ids.add(after_id)
        self._host._visitor_after = after_id
        return after_id

    def finish(self) -> None:
        if self._finished:
            return
        self._cleanup()
        self._on_finish()

    def cancel(self, *, remove_canvas_items: bool = True) -> None:
        if not self._finished:
            self._cleanup(remove_canvas_items=remove_canvas_items)

    def _cleanup(self, *, remove_canvas_items: bool = True) -> None:
        self._finished = True
        for after_id in self._after_ids:
            self.root.after_cancel(after_id)
            if self._host._visitor_after == after_id:
                self._host._visitor_after = None
        self._after_ids.clear()
        if remove_canvas_items:
            self.canvas.delete(self.tag)


def load_visitor_plugins(directory: Path) -> dict[str, VisitorPlugin]:
    """Load one ``PLUGIN`` declaration from each Python file in ``directory``."""
    plugins: dict[str, VisitorPlugin] = {}
    if not directory.is_dir():
        return plugins

    for path in sorted(directory.glob("*.py")):
        if path.name.startswith("_"):
            continue
        if not re.fullmatch(r"[a-z][a-z0-9_]*\.py", path.name):
            raise ValueError(f"Invalid visitor plugin filename: {path.name}")
        module_name = f"_greenman_visitor_plugin_{path.stem}"
        spec = importlib.util.spec_from_file_location(module_name, path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Could not load visitor plugin: {path}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        try:
            spec.loader.exec_module(module)
        except Exception:
            del sys.modules[module_name]
            raise
        plugin = getattr(module, "PLUGIN", None)
        if not isinstance(plugin, VisitorPlugin):
            raise TypeError(
                f"{path} must define PLUGIN as a VisitorPlugin instance"
            )
        if not re.fullmatch(r"[a-z][a-z0-9_]*", plugin.name):
            raise ValueError(f"Invalid visitor plugin name {plugin.name!r} in {path}")
        if plugin.name in plugins:
            raise ValueError(f"Duplicate visitor plugin name: {plugin.name}")
        plugins[plugin.name] = plugin
    return plugins
