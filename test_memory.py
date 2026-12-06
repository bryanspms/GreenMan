import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from memory import (
    DEFAULT_MEMORY_CATEGORY,
    MAX_MEMORY_FACT_LENGTH,
    PersistentMemory,
)


class PersistentMemoryTests(unittest.TestCase):
    def test_add_persists_and_loads_legacy_entries(self) -> None:
        with TemporaryDirectory() as folder:
            path = Path(folder) / "memories.json"
            path.write_text(
                json.dumps(
                    [
                        {
                            "id": "legacy1",
                            "fact": "The project uses pytest.",
                            "created_at": "2026-01-01T00:00:00+00:00",
                        }
                    ]
                ),
                encoding="utf-8",
            )

            memory = PersistentMemory(path)
            success, message = memory.add(
                "Use Firefox for this workflow.", "successful_workflow"
            )

            self.assertTrue(success)
            self.assertIn("successful_workflow", message)
            reloaded = PersistentMemory(path)
            self.assertEqual(reloaded.items[0]["category"], DEFAULT_MEMORY_CATEGORY)
            self.assertEqual(
                reloaded.items[1]["category"], "successful_workflow"
            )

    def test_relevant_prefers_query_matches_and_limits_prompt_context(self) -> None:
        with TemporaryDirectory() as folder:
            memory = PersistentMemory(Path(folder) / "memories.json")
            memory.add("The user prefers compact terminal output.", "preference")
            memory.add("The Green Man repository uses Python.", "project")
            memory.add("Use the accessible title for window actions.", "correction")

            selected = memory.format_for_prompt("How should Python tests run?", max_injected=1)
            self.assertIn("repository", selected)
            self.assertNotIn("accessible title", selected)
            prompt = memory.format_for_prompt("window title", max_injected=1)
            self.assertIn("accessible title", prompt)
            self.assertNotIn("repository uses Python", prompt)

    def test_duplicate_invalid_and_oversized_facts_are_rejected_safely(self) -> None:
        with TemporaryDirectory() as folder:
            path = Path(folder) / "memories.json"
            memory = PersistentMemory(path)

            self.assertTrue(memory.add("Use local tools.", "preference")[0])
            self.assertTrue(memory.add(" use LOCAL tools. ", "general")[0])
            self.assertFalse(memory.add("Temporary", "not-a-category")[0])
            self.assertFalse(memory.add("x" * (MAX_MEMORY_FACT_LENGTH + 1))[0])
            self.assertEqual(len(PersistentMemory(path).items), 1)

    def test_corrupt_file_is_preserved_and_reported(self) -> None:
        with TemporaryDirectory() as folder:
            path = Path(folder) / "memories.json"
            path.write_text("{broken json", encoding="utf-8")

            memory = PersistentMemory(path)

            self.assertEqual(memory.items, [])
            self.assertIsNotNone(memory.load_error)
            self.assertIsNotNone(memory.corrupt_backup_path)
            self.assertTrue(memory.corrupt_backup_path.is_file())
            self.assertEqual(
                memory.corrupt_backup_path.read_text(encoding="utf-8"),
                "{broken json",
            )
            self.assertFalse(path.exists())
            self.assertTrue(memory.add("Recovered memory.", "general")[0])
            self.assertTrue(path.is_file())

    def test_forget_does_not_change_storage_when_save_fails(self) -> None:
        with TemporaryDirectory() as folder:
            path = Path(folder) / "memories.json"
            memory = PersistentMemory(path)
            self.assertTrue(memory.add("Keep this memory.", "general")[0])

            with patch.object(memory, "_save_locked", side_effect=OSError("Simulated save error.")):
                success, message = memory.forget("Keep this")

            self.assertFalse(success)
            self.assertIn("Simulated save error", message)
            self.assertEqual(len(memory.items), 1)
            self.assertEqual(len(PersistentMemory(path).items), 1)

    def test_add_rolls_back_reinforcement_when_save_fails(self) -> None:
        with TemporaryDirectory() as folder:
            path = Path(folder) / "memories.json"
            memory = PersistentMemory(path)
            self.assertTrue(memory.add("Keep this memory.", "general")[0])
            with patch.object(memory, "_save_locked", side_effect=OSError("disk full")):
                success, message = memory.add("Keep this memory.", "preference")
            self.assertFalse(success)
            self.assertIn("disk full", message)
            self.assertEqual(memory.items, PersistentMemory(path).items)

    def test_record_episode_reports_failed_save(self) -> None:
        with TemporaryDirectory() as folder:
            memory = PersistentMemory(Path(folder) / "memories.json")
            with patch.object(memory, "_save_locked", side_effect=OSError("disk full")):
                success, message = memory.record_episode(
                    tool_name="run_command", summary="command failed", outcome="error"
                )
            self.assertFalse(success)
            self.assertIn("disk full", message)
            self.assertEqual(memory.items, [])

    def test_prompt_excludes_past_action_episodes(self) -> None:
        with TemporaryDirectory() as folder:
            memory = PersistentMemory(Path(folder) / "memories.json")
            memory.record_episode(
                tool_name="write_file", summary="write_file(path='simon_game.py') succeeded.", outcome="success"
            )
            memory.add("User prefers tabs.", "preference")
            block = memory.format_for_prompt("make a new game")
            self.assertIn("User prefers tabs.", block)
            self.assertNotIn("simon_game.py", block)


if __name__ == "__main__":
    unittest.main()
