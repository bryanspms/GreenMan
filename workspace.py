from __future__ import annotations

from pathlib import Path


class WorkspacePathError(ValueError):
    pass


def resolve_workspace_path(root: Path, relative_path: str) -> Path:
    workspace = root.resolve()
    target = (workspace / relative_path).resolve()
    if not target.is_relative_to(workspace):
        raise WorkspacePathError("Path must stay inside the selected workspace folder.")
    return target


def is_valid_workspace(root: Path | None) -> bool:
    return root is not None and root.is_dir()
