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


if __name__ == "__main__":
    unittest.main()
