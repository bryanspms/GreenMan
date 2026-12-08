import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from visitor_plugins import VisitorContext, load_visitor_plugins


class VisitorPluginTests(unittest.TestCase):
    def test_existing_visitors_are_loaded_as_individual_plugins(self) -> None:
        from face import VISITOR_TYPES

        plugins = load_visitor_plugins(Path(__file__).parent / "animation_plugins")

        self.assertEqual(set(plugins), set(VISITOR_TYPES))

    def test_loads_plugin_declared_in_folder_module(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            plugin_path = Path(temporary_directory) / "firefly.py"
            plugin_path.write_text(
                "from visitor_plugins import VisitorPlugin\n"
                "PLUGIN = VisitorPlugin('firefly', lambda context: None)\n",
                encoding="utf-8",
            )

            plugins = load_visitor_plugins(Path(temporary_directory))

        self.assertEqual(list(plugins), ["firefly"])
        self.assertEqual(plugins["firefly"].name, "firefly")

    def test_rejects_plugin_with_missing_sound_asset(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            plugin_path = Path(temporary_directory) / "firefly.py"
            plugin_path.write_text(
                "from pathlib import Path\n"
                "from visitor_plugins import VisitorPlugin\n"
                "PLUGIN = VisitorPlugin(\n"
                "    'firefly', lambda context: None,\n"
                "    {'hum': Path(__file__).with_name('missing.wav')},\n"
                ")\n",
                encoding="utf-8",
            )

            with self.assertRaisesRegex(FileNotFoundError, "missing.wav"):
                load_visitor_plugins(Path(temporary_directory))

    def test_context_cleans_up_scheduled_work_when_cancelled(self) -> None:
        root = SimpleNamespace(
            after=Mock(return_value="timer-1"),
            after_cancel=Mock(),
        )
        canvas = SimpleNamespace(delete=Mock())
        host = SimpleNamespace(
            root=root,
            canvas=canvas,
            colors={"text": "#000"},
            scale=2.0,
            animations_enabled=True,
            _visitor_after=None,
        )
        on_finish = Mock()
        context = VisitorContext(host, on_finish)
        callback = Mock()

        context.after(25, callback)
        context.cancel()

        root.after_cancel.assert_called_once_with("timer-1")
        canvas.delete.assert_called_once_with(context.tag)
        callback.assert_not_called()
        on_finish.assert_not_called()
        self.assertTrue(context.enabled)
        self.assertEqual(context.scale, 2.0)

    def test_context_finish_notifies_host_once(self) -> None:
        root = SimpleNamespace(after=Mock(), after_cancel=Mock())
        canvas = SimpleNamespace(delete=Mock())
        host = SimpleNamespace(
            root=root,
            canvas=canvas,
            colors={},
            scale=1.0,
            animations_enabled=True,
            _visitor_after=None,
        )
        on_finish = Mock()
        context = VisitorContext(host, on_finish)

        context.finish()
        context.finish()

        on_finish.assert_called_once_with()
        canvas.delete.assert_called_once_with(context.tag)
        with self.assertRaises(RuntimeError):
            context.after(10, Mock())

    def test_context_stops_plugin_sound_when_finished_or_cancelled(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            sound_path = Path(temporary_directory) / "buzz.wav"
            sound_path.touch()
            root = SimpleNamespace(after=Mock(), after_cancel=Mock())
            canvas = SimpleNamespace(delete=Mock())
            play_sound = Mock()
            stop_sound = Mock()
            host = SimpleNamespace(
                root=root,
                canvas=canvas,
                colors={},
                scale=1.0,
                animations_enabled=True,
                _visitor_after=None,
                _on_visitor_sound=play_sound,
                _on_visitor_sound_stop=stop_sound,
            )
            context = VisitorContext(
                host, Mock(), sounds={"buzz": sound_path}
            )

            context.play_sound("buzz")
            self.assertTrue(context.sound_active)
            play_sound.assert_called_once_with(sound_path)
            context.cancel()
            context.cancel()

            stop_sound.assert_called_once_with()
            self.assertFalse(context.sound_active)

    def test_context_requires_declared_sound_name(self) -> None:
        host = SimpleNamespace(
            root=SimpleNamespace(after=Mock(), after_cancel=Mock()),
            canvas=SimpleNamespace(delete=Mock()),
            colors={},
            scale=1.0,
            animations_enabled=True,
            _visitor_after=None,
            _on_visitor_sound=None,
            _on_visitor_sound_stop=None,
        )
        context = VisitorContext(host, Mock())

        with self.assertRaisesRegex(KeyError, "missing"):
            context.play_sound("missing")

    def test_built_in_plugin_sound_assets_exist_under_plugin_tree(self) -> None:
        plugin_dir = Path(__file__).parent / "animation_plugins"
        plugins = load_visitor_plugins(plugin_dir)
        sound_paths = {
            path
            for plugin in plugins.values()
            for path in plugin.sounds.values()
        }

        self.assertTrue(sound_paths)
        self.assertTrue(all(path.is_file() for path in sound_paths))
        self.assertTrue(
            all(plugin_dir in path.parents for path in sound_paths)
        )


if __name__ == "__main__":
    unittest.main()
