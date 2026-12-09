# Visitor animation plugins

Green Man loads visitor plugins from the `animation_plugins/` directory beside
`app.py` when the face is created. Each plugin is a Python module declaring a
`PLUGIN` value. New plugins join the visitor rotation automatically; the
rotation is shuffled so each visitor runs once per round.

## Add a plugin

1. Create a lowercase Python file in `animation_plugins/`, for example
   `firefly.py`. Names must start with a letter and contain only lowercase
   letters, digits, or underscores.
2. Optional: Place any 16-bit PCM `.wav` sound files in
   `animation_plugins/audio/` (for example `firefly-hum.wav`).
3. Define a `start(context)` function, call `context.play_sound("<name>")` inside
   your frame callback when audio should play, and export a `VisitorPlugin` with
   its `sounds` mapping.
4. Restart Green Man to load the new module and register its declared audio
   files.

The plugin name must use the same lowercase naming rules and be unique among
all loaded plugins, including the built-ins. A duplicate name or invalid plugin
raises an error during loading.

## Example: Firefly (with sound)

This example moves a glowing firefly across the face for five seconds while
playing a looping hum sound whenever audio is not already active:

```python
import math
from pathlib import Path
import time

from visitor_plugins import VisitorContext, VisitorPlugin


def start(context: VisitorContext) -> None:
    canvas = context.canvas
    width = canvas.winfo_reqwidth()
    height = canvas.winfo_reqheight()
    started = time.monotonic()
    duration = 5.0
    halo = canvas.create_oval(
        0, 0, 0, 0, fill="", outline="#e1e65c", width=2, tags=context.tag
    )
    core = canvas.create_oval(
        0, 0, 0, 0, fill="#fff5a6", outline="#fffbd0", tags=context.tag
    )

    def tick() -> None:
        if not context.enabled:
            context.finish()
            return

        elapsed = time.monotonic() - started
        progress = elapsed / duration
        if progress >= 1.0:
            context.finish()
            return

        if not context.sound_active:
            context.play_sound("hum")

        x = width * progress
        y = height * 0.48 + height * 0.05 * math.sin(elapsed * 2.7)
        radius = 3.0 + 0.6 * math.sin(elapsed * 8.0)
        canvas.coords(
            halo, x - radius * 2, y - radius * 2, x + radius * 2, y + radius * 2
        )
        canvas.coords(core, x - radius, y - radius, x + radius, y + radius)
        context.after(50, tick)

    tick()


PLUGIN = VisitorPlugin(
    name="firefly",
    start=start,
    sounds={
        "hum": Path(__file__).resolve().parent / "audio" / "firefly-hum.wav",
    },
)
```

## Plugin API and lifecycle

`VisitorPlugin` takes a unique `name`, a `start(context)` callback, and an
optional `sounds` dictionary mapping sound names to `.wav` file paths. The
context provides:

| Member | Purpose |
| --- | --- |
| `canvas` | Draw and update Tkinter canvas items. |
| `root` | Access the Tkinter root when needed. |
| `colors` | Current face color mapping. |
| `scale` | Face scale factor. |
| `tag` | Shared canvas tag for this visitor's items. |
| `enabled` | Whether face animations are enabled. |
| `after(milliseconds, callback)` | Schedule a frame; Green Man tracks it for cleanup. |
| `finish()` | End the visit, cancel scheduled frames, remove tagged items, and schedule the next visitor. |
| `sounds` | Read-only mapping of sound names to their declared audio paths. |
| `play_sound(name)` | Play a sound declared by this plugin. |
| `stop_sound()` | Stop this plugin's active sound. |
| `sound_active` | Whether this plugin currently has a sound marked active. |

### Audio rules and troubleshooting

* **Declare `sounds` on `VisitorPlugin`:** `context.play_sound(name)` only plays
  keys registered in the plugin's `sounds={...}` dictionary.
* **Guard with `context.sound_active`:** Because `tick()` runs every frame,
  check `if not context.sound_active:` before calling `context.play_sound(...)`
  so a new playback does not immediately cancel and restart the active clip on
  every frame.
* **Use uncompressed 16-bit PCM `.wav` files:** Keep audio files in
  `animation_plugins/audio/` encoded as 16-bit PCM WAV (`sampwidth == 2`). If
  playback fails, Green Man reports the error in the status bar prefixed with
  `Visitor audio:`.
* **Automatic cleanup:** Every declared sound path must exist on disk when
  Green Man loads plugins, and sound names must follow the same lowercase
  naming rules as plugin names. `context.finish()`, cancellation, animation
  disablement, and face destruction stop any active plugin sound
  automatically.

Tag every canvas item with `context.tag`; otherwise Green Man cannot remove it
when the animation ends. Use `context.after(...)` rather than `root.after(...)`
for recurring work so scheduled callbacks are cancelled when the visitor is
finished, animations are disabled, or the face is closed. Call `context.finish()`
when the animation reaches its natural end. Check `context.enabled` in the
frame callback if the plugin needs to handle being disabled while a frame is
running.

## Remove or disable a plugin

To remove a plugin, close Green Man and delete its `.py` file and any
plugin-owned sound files from `animation_plugins/audio/`, then restart the app.
Keep shared audio files while any plugin still references them. To disable a
plugin temporarily, move its `.py` file outside `animation_plugins/`; Green Man
loads every valid `.py` file there at startup.

Built-in visitors are plugins too: `ants.py`, `bee.py`, `bird.py`, `butterfly.py`,
`fly.py`, `moth.py`, `owl.py`, `spider.py`, and `woodpecker.py`. Their audio
files are in `animation_plugins/audio/`; moth and butterfly share the flutter
sound. Files beginning with `_` are shared implementation helpers and are not
loaded as plugins. If removing a built-in, leave shared helpers and audio in
place when another plugin still uses them.

## Trust and testing

Plugins are ordinary Python modules, not sandboxed extensions. They run with
Green Man's permissions, so only load code you trust. After changing a plugin,
the visitor-specific tests can be run with:

```bash
.venv/bin/python -m unittest test_visitor_plugins test_face
```