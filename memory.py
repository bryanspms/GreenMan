from __future__ import annotations

import json
import os
import re
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_MEMORY_CATEGORY = "general"
MEMORY_CATEGORIES = frozenset(
    {
        "profile",
        "preference",
        "project",
        "successful_workflow",
        "correction",
        "action_episode",
        "general",
    }
)

CORE_CATEGORIES = frozenset({"profile", "preference", "correction"})


def default_memory_path() -> Path:
    data_home = Path(
        os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")
    ).expanduser()
    return data_home / "local-green-man-assistant" / "memories.json"


def _tokenize(text: str) -> set[str]:
    return {
        tok
        for tok in re.findall(r"[a-z0-9_.-]+", text.casefold())
        if len(tok) > 2
    }


class PersistentMemory:
    """Thread-safe store for durable facts, lessons, and action episodes."""

    def __init__(self, path: Path | None = None, max_items: int = 2000) -> None:
        self.path = path or default_memory_path()
        self.max_items = max_items
        self._lock = threading.Lock()
        self.items: list[dict] = []
        self.load_error: str | None = None
        self.corrupt_backup_path: Path | None = None
        self.load()

    def load(self) -> None:
        with self._lock:
            self.load_error = None
            self.corrupt_backup_path = None
            if not self.path.is_file():
                self.items = []
                return
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as error:
                self.load_error = f"Could not load persistent memory ({error})."
                self._backup_corrupt_file()
                self.items = []
                return
            if not isinstance(raw, list):
                self.load_error = "Persistent memory file had unexpected structure."
                self._backup_corrupt_file()
                self.items = []
                return
            cleaned: list[dict] = []
            for entry in raw:
                if not isinstance(entry, dict) or not isinstance(entry.get("fact"), str):
                    continue
                fact = " ".join(entry["fact"].split()).strip()
                if not fact:
                    continue
                category = str(entry.get("category") or DEFAULT_MEMORY_CATEGORY).strip().lower()
                if category not in MEMORY_CATEGORIES:
                    category = DEFAULT_MEMORY_CATEGORY
                now_iso = datetime.now(timezone.utc).isoformat()
                cleaned.append(
                    {
                        "id": str(entry.get("id") or uuid.uuid4().hex[:8]),
                        "fact": fact,
                        "category": category,
                        "created_at": str(entry.get("created_at") or now_iso),
                        "last_used": str(entry.get("last_used") or entry.get("created_at") or now_iso),
                        "use_count": int(entry.get("use_count", 1) or 1),
                    }
                )
            self.items = cleaned[-self.max_items :]

    def _backup_corrupt_file(self) -> None:
        try:
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            backup = self.path.with_name(f"{self.path.stem}.corrupt-{stamp}.json")
            self.path.replace(backup)
            self.corrupt_backup_path = backup
        except OSError:
            pass

    def _save_locked(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.path.with_suffix(".json.tmp")
        tmp_path.write_text(
            json.dumps(self.items, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        tmp_path.replace(self.path)

    def _trim_locked(self) -> None:
        if len(self.items) <= self.max_items:
            return
        episodes = [i for i in self.items if i.get("category") == "action_episode"]
        durable = [i for i in self.items if i.get("category") != "action_episode"]
        if len(durable) >= self.max_items:
            self.items = durable[-self.max_items :]
        else:
            keep_episodes = self.max_items - len(durable)
            self.items = durable + episodes[-keep_episodes:]

    def add(
        self,
        fact: str,
        category: str = DEFAULT_MEMORY_CATEGORY,
    ) -> tuple[bool, str]:
        normalized = " ".join(fact.split()).strip()
        if not normalized:
            return False, "Memory fact cannot be empty."
        cat = category.strip().lower() if isinstance(category, str) else DEFAULT_MEMORY_CATEGORY
        if cat not in MEMORY_CATEGORIES:
            cat = DEFAULT_MEMORY_CATEGORY
        now_iso = datetime.now(timezone.utc).isoformat()
        with self._lock:
            for existing in self.items:
                if existing["fact"].casefold() == normalized.casefold():
                    existing["use_count"] = int(existing.get("use_count", 1)) + 1
                    existing["last_used"] = now_iso
                    if cat != DEFAULT_MEMORY_CATEGORY:
                        existing["category"] = cat
                    self._save_locked()
                    return True, f"Reinforced memory [{existing['id']}] ({existing['category']}): {existing['fact']}"
            item = {
                "id": uuid.uuid4().hex[:8],
                "fact": normalized,
                "category": cat,
                "created_at": now_iso,
                "last_used": now_iso,
                "use_count": 1,
            }
            self.items.append(item)
            self._trim_locked()
            self._save_locked()
        return True, f"Remembered [{item['id']}] ({cat}): {normalized}"

    def record_episode(
        self,
        *,
        tool_name: str,
        summary: str,
        outcome: str,
        lesson: str | None = None,
    ) -> None:
        clean_summary = " ".join(summary.split()).strip()[:260]
        if clean_summary:
            self.add(
                f"[{outcome.upper()}] {tool_name}: {clean_summary}",
                category="action_episode",
            )
        if lesson and lesson.strip():
            lesson_cat = "correction" if outcome in {"blocked", "error", "denied"} else "successful_workflow"
            self.add(lesson.strip(), category=lesson_cat)

    def forget(self, query: str) -> tuple[bool, str]:
        needle = query.strip().casefold()
        if not needle:
            return False, "Provide an ID or text to forget."
        with self._lock:
            kept = [
                item
                for item in self.items
                if item["id"].casefold() != needle
                and needle not in item["fact"].casefold()
            ]
            removed_count = len(self.items) - len(kept)
            if removed_count == 0:
                return False, f"No matching memory found for {query!r}."
            self.items = kept
            self._save_locked()
        return True, f"Forgot {removed_count} matching memory item(s)."

    def list_formatted(self, limit: int = 50) -> str:
        with self._lock:
            if not self.items:
                return f"No saved memories yet ({self.path})."
            total = len(self.items)
            shown = self.items[-limit:]
            lines = [
                f"{idx}. [{item['id']}] ({item.get('category', 'general')}, x{item.get('use_count', 1)}) {item['fact']}"
                for idx, item in enumerate(shown, start=max(1, total - len(shown) + 1))
            ]
        header = f"Saved memories ({total} total in {self.path}):\n"
        return header + "\n".join(lines)

    def format_for_prompt(self, query: str = "", max_injected: int = 40, max_chars: int = 6000) -> str:
        with self._lock:
            if not self.items:
                return ""
            query_tokens = _tokenize(query)
            total = len(self.items)
            scored: list[tuple[float, int, dict]] = []
            for idx, item in enumerate(self.items):
                cat = item.get("category", DEFAULT_MEMORY_CATEGORY)
                fact_tokens = _tokenize(item["fact"])
                overlap = len(query_tokens & fact_tokens)
                recency_bonus = (idx + 1) / max(1, total)
                use_bonus = min(2.0, 0.25 * int(item.get("use_count", 1)))
                cat_bonus = 2.0 if cat in CORE_CATEGORIES else (1.0 if cat in {"successful_workflow", "correction"} else 0.0)
                score = (overlap * 3.0) + cat_bonus + use_bonus + recency_bonus
                scored.append((score, idx, item))

            scored.sort(key=lambda row: (row[0], row[1]), reverse=True)
            selected: list[dict] = []
            used_chars = 0
            for _, _, item in scored:
                if len(selected) >= max_injected:
                    break
                line = f"- [{item['id']}] ({item.get('category', 'general')}) {item['fact']}"
                if used_chars + len(line) > max_chars:
                    continue
                selected.append(item)
                used_chars += len(line) + 1

            now_iso = datetime.now(timezone.utc).isoformat()
            for item in selected:
                item["last_used"] = now_iso

        if not selected:
            return ""
        lines = [
            f"- [{item['id']}] ({item.get('category', 'general')}) {item['fact']}"
            for item in selected
        ]
        return (
            "Persistent memories and learned experience from previous sessions "
            "(apply relevant lessons and user preferences):\n"
            + "\n".join(lines)
        )
