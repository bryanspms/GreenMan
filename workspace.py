from __future__ import annotations

import ast
import os
import re
import shlex
from pathlib import Path


class WorkspacePathError(ValueError):
    pass


def has_escaped_line_breaks(path: Path, content: str) -> bool:
    if r"\n" not in content:
        return False
    if path.suffix.casefold() == ".py":
        try:
            ast.parse(content)
        except SyntaxError as error:
            if (
                error.msg == "unexpected character after line continuation character"
                and error.text is not None
                and error.offset is not None
            ):
                index = error.offset - 1
                return (
                    error.text[max(0, index - 1):index + 1] == r"\n"
                    or error.text[index:index + 2] == r"\n"
                )
        return False
    if path.suffix.casefold() in {".md", ".markdown"} and "\n" not in content:
        outside_code = re.sub(r"(`+).*?\1", "", content)
        return (
            re.match(r"\s{0,3}#{1,6}\s", outside_code) is not None
            and outside_code.count(r"\n") >= 3
            and re.search(r"\\n\\n#{1,6}\s", outside_code) is not None
        )
    return False


def resolve_workspace_path(root: Path, relative_path: str) -> Path:
    workspace = root.resolve()
    target = (workspace / relative_path).resolve()
    if not target.is_relative_to(workspace):
        raise WorkspacePathError("Path must stay inside the selected workspace folder.")
    return target


def python_syntax_report(root: Path, relative_paths: list[str]) -> list[str]:
    """Compile-check written .py files; this checks syntax only, not behavior."""
    lines: list[str] = []
    for relative in dict.fromkeys(relative_paths):
        if not relative.endswith(".py"):
            continue
        try:
            source = resolve_workspace_path(root, relative).read_text(encoding="utf-8")
            compile(source, relative, "exec")
            lines.append(f"- {relative}: syntax OK")
        except SyntaxError as error:
            lines.append(f"- {relative}: SYNTAX ERROR line {error.lineno}: {error.msg}")
        except (OSError, ValueError):
            lines.append(f"- {relative}: could not be checked")
    return lines


TEST_SEARCH_SKIPPED_DIRS = frozenset(
    {".git", ".venv", "venv", "env", "node_modules", "__pycache__", "site-packages"}
)


def find_test_scripts(root: Path, limit: int = 50) -> list[str]:
    """Return workspace-relative test_*.py paths, skipping environments and caches."""
    found: list[str] = []
    for current, directories, files in os.walk(root):
        directories[:] = sorted(
            name for name in directories if name not in TEST_SEARCH_SKIPPED_DIRS
        )
        for name in sorted(files):
            if name.startswith("test_") and name.endswith(".py"):
                found.append((Path(current) / name).relative_to(root).as_posix())
                if len(found) >= limit:
                    return found
    return found


def workspace_test_command(root: Path) -> str | None:
    """Build one shell command that runs the workspace's test_*.py scripts."""
    if not find_test_scripts(root, limit=1):
        return None
    venv_python = root / ".venv" / "bin" / "python"
    python = shlex.quote(".venv/bin/python" if venv_python.exists() else "python3")
    return (
        "export PYTHONDONTWRITEBYTECODE=1; "
        f"if {python} -c 'import pytest' 2>/dev/null; then {python} -m pytest -q -p no:cacheprovider; "
        f"else {python} -m unittest discover -s . -p 'test_*.py'; fi"
    )


def is_valid_workspace(root: Path | None) -> bool:
    return root is not None and root.is_dir()


WORKSPACE_FILE_COMMANDS = frozenset({"mkdir", "touch", "cp", "mv", "rm", "rmdir", "ls", "cat", "pwd"})
_SHELL_SYNTAX = re.compile(r"[;&|<>$`(){}\\!~*?\[\]\n\r]")


def command_stays_in_workspace(root: Path, command: str) -> bool:
    """True only for a single simple file command whose every path is inside the workspace."""
    if _SHELL_SYNTAX.search(command):
        return False
    try:
        words = shlex.split(command)
    except ValueError:
        return False
    if not words or words[0] not in WORKSPACE_FILE_COMMANDS:
        return False
    workspace = root.resolve()
    for word in words[1:]:
        if word.startswith("-"):
            if "=" in word:
                return False
            continue
        target = (workspace / word).resolve()
        if not target.is_relative_to(workspace):
            return False
        if target == workspace and words[0] in {"rm", "rmdir", "mv"}:
            return False
    return True
