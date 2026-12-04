import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, Mock, patch
from urllib.error import URLError

from app import DesktopAgent
from memory import PersistentMemory
from ollama_client import OllamaEmbeddingError, embed_ollama_texts


class SemanticMemoryTests(unittest.TestCase):
    def test_paraphrase_ranking_cache_and_forgetting(self) -> None:
        with TemporaryDirectory() as folder:
            path = Path(folder) / "memories.json"
            memory = PersistentMemory(path)
            memory.add("I prefer bicycles.", "general")
            memory.add("I prefer sandwiches.", "general")
            inputs = []

            def embed(texts: list[str]) -> list[list[float]]:
                inputs.append(texts)
                return [
                    [1.0, 0.0] if "bicycles" in text or "cycling" in text
                    else [0.0, 1.0]
                    for text in texts
                ]

            prompt = memory.format_for_prompt(
                "cycling", max_injected=1, embed=embed, embedding_cache_key="local"
            )
            self.assertIn("bicycles", prompt)
            self.assertNotIn("sandwiches", prompt)
            memory.format_for_prompt("cycling", embed=embed, embedding_cache_key="local")
            self.assertEqual(len(inputs), 3)
            self.assertEqual(inputs[-1], ["search_query: cycling"])
            self.assertNotIn("search_query", path.read_text(encoding="utf-8"))
            self.assertNotIn("embedding", path.read_text(encoding="utf-8"))

            memory.forget("bicycles")
            self.assertFalse(any("bicycles" in key[1] for key in memory._embedding_cache))
            memory.add("I enjoy trains.", "general")
            memory.format_for_prompt("cycling", embed=embed, embedding_cache_key="local")
            self.assertEqual(inputs[-2], ["search_document: I enjoy trains."])
            memory.format_for_prompt("cycling", embed=embed, embedding_cache_key="other")
            self.assertEqual(len(inputs[-2]), 2)

    def test_ollama_embedding_request_and_invalid_responses(self) -> None:
        opener = MagicMock()
        opener.return_value.__enter__.return_value.read.return_value = (
            b'{"embeddings":[[3,4],[0,2]]}'
        )
        vectors = embed_ollama_texts(
            "http://localhost:11434", ["first", "second"], open_url=opener
        )
        self.assertEqual(vectors, [[0.6, 0.8], [0.0, 1.0]])
        request = opener.call_args.args[0]
        self.assertEqual(request.full_url, "http://localhost:11434/api/embed")
        self.assertEqual(
            json.loads(request.data),
            {"model": "nomic-embed-text:v1.5", "input": ["first", "second"], "truncate": False},
        )
        for response in (
            b'{"embeddings":[]}',
            b'{"embeddings":[[0,0],[1,0]]}',
            b'{"embeddings":[[1,0],[1]]}',
            b'{"embeddings":[[1,NaN],[1,0]]}',
            b'not-json',
        ):
            with self.subTest(response=response):
                opener.return_value.__enter__.return_value.read.return_value = response
                with self.assertRaises(RuntimeError):
                    embed_ollama_texts("http://localhost:11434", ["a", "b"], open_url=opener)
        with self.assertRaises(ValueError):
            embed_ollama_texts("http://example.com", ["a"], open_url=opener)
        with self.assertRaisesRegex(RuntimeError, "offline"):
            embed_ollama_texts(
                "http://localhost:11434", ["a"], open_url=Mock(side_effect=URLError("offline"))
            )

    def test_unavailable_embeddings_warn_and_preserve_chat(self) -> None:
        with TemporaryDirectory() as folder:
            agent = DesktopAgent.__new__(DesktopAgent)
            agent.memory = PersistentMemory(Path(folder) / "memories.json")
            agent.memory.add("Use local tools.", "preference")
            agent.messages = [
                {"role": "system", "content": "System prompt."},
                {"role": "user", "content": "local tools"},
            ]
            agent.root = Mock()
            agent.root.after.side_effect = lambda _delay, callback, *args: callback(*args)
            agent._append = Mock()
            agent._finish = Mock()
            agent._chat = Mock(return_value={"message": {"content": "Done."}})
            with patch("app.embed_ollama_texts", side_effect=OllamaEmbeddingError("offline")):
                agent._run_turn("http://localhost:11434", "llama3.1:8b")
            agent._append.assert_called_once()
            self.assertIn("using keyword ranking", agent._append.call_args.args[1])
            self.assertIn("Use local tools.", agent.messages[0]["content"])
            agent._chat.assert_called()
            self.assertEqual(agent._finish.call_args.args[1], None)

    def test_chat_uses_semantic_memory(self) -> None:
        with TemporaryDirectory() as folder:
            agent = DesktopAgent.__new__(DesktopAgent)
            agent.memory = PersistentMemory(Path(folder) / "memories.json")
            agent.memory.add("I enjoy riding bicycles.")
            for index in range(41):
                agent.memory.add(f"Unrelated fact {index}.")
            agent.messages = [
                {"role": "system", "content": "System prompt."},
                {"role": "user", "content": "cycling"},
            ]
            agent.root = Mock()
            agent.root.after.side_effect = lambda _delay, callback, *args: callback(*args)
            agent._finish = Mock()
            agent._chat = Mock(return_value={"message": {"content": "Done."}})

            def embed(_url: str, texts: list[str]) -> list[list[float]]:
                return [
                    [1.0, 0.0] if "bicycles" in text or "cycling" in text
                    else [0.0, 1.0]
                    for text in texts
                ]

            with patch("app.embed_ollama_texts", side_effect=embed):
                agent._run_turn("http://localhost:11434", "llama3.1:8b")
            self.assertIn("I enjoy riding bicycles.", agent.messages[0]["content"])
            self.assertNotIn("Unrelated fact 0.", agent.messages[0]["content"])
            self.assertEqual(agent._finish.call_args.args[1], None)

    def test_episode_save_failure_is_shown(self) -> None:
        agent = DesktopAgent.__new__(DesktopAgent)
        agent.memory = Mock()
        agent.memory.record_episode.return_value = (False, "disk full")
        agent.root = Mock()
        agent._append = Mock()
        agent._learn_from_tool_outcome("run_command", {}, "Exit code: 1", False)
        agent.root.after.assert_called_once_with(0, agent._append, "Memory warning", "disk full")


if __name__ == "__main__":
    unittest.main()
