"""Green Man - Coding Project mode patch (with multi-file writes).

Run from the folder containing app.py:
    python3 patch_coding_mode.py

What it does:
1. Adds CODING_PROJECT_INSTRUCTIONS (stay-on-target coding behavior).
2. Adds new Assistant mode "Coding project" = list_files + read_file +
   view_image + write_file + write_files + run_command in one mode.
3. Adds write_files tool: write MANY files in ONE tool call = ONE approval.
   This is how Green Man creates entire coding projects without fighting you.
4. Makes write_file/write_files auto-create parent directories.
5. Adds "remember approval for workspace actions" so big builds don't spam dialogs.
6. Improves tool descriptions for coder models (qwen2.5-coder:7b etc).

Creates app.py.bak before editing. Re-run is safe (skips if already patched).
"""
from __future__ import annotations
from pathlib import Path
import sys

APP = Path(__file__).resolve().parent / "app.py"

CODING_INSTRUCTIONS = '''
CODING_PROJECT_INSTRUCTIONS = """You are in Coding project mode. The user wants help building software.

Rules for this mode:
1. Stay on target: build what was asked. Do not lecture about capabilities - act.
2. Always start with list_files path="." to see the chosen workspace, then read_file
   any relevant files before editing them.
3. Workspace file tool paths are relative to the selected workspace folder.
   Use '.' for the workspace root, never '/'. Never access paths outside the workspace.
4. To create an entire project, prefer ONE write_files call containing ALL files
   (e.g. src/main.py, requirements.txt, README.md, tests/test_app.py) with complete,
   working contents (no placeholders, no truncation). Parent folders are created
   automatically. Use single write_file only for one-off edits.
5. After writing, verify with list_files and read_file, then use run_command to
   test (e.g. "python3 -m py_compile src/main.py" or "python3 -m pytest -q").
6. If write_files/write_file or run_command asks for user approval, briefly say what
   you are about to do and wait for the tool result. Never claim files were written
   or tests passed unless the tool result confirms it.
7. If the workspace is missing, ask the user to choose a workspace folder first.
8. Build incrementally: scaffolding first, then code, then tests, then run.
"""
'''

WRITE_FILES_TOOL = '''    {
        "type": "function",
        "function": {
            "name": "write_files",
            "description": (
                "Write multiple UTF-8 text files under the chosen workspace folder "
                "in ONE action (one approval). Takes 'files': a list of "
                "{path, content} objects with workspace-relative paths. Parent "
                "folders are created automatically. Prefer this over repeated "
                "write_file calls when creating an entire project."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "files": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "path": {"type": "string"},
                                "content": {"type": "string"},
                            },
                            "required": ["path", "content"],
                        },
                    }
                },
                "required": ["files"],
            },
        },
    },
'''

def must_find(text: str, needle: str, label: str) -> None:
    if needle not in text:
        print(f"FAILED: could not find {label} in app.py")
        print("Your app.py may differ from the expected version. Aborting (no changes made).")
        sys.exit(1)

def main() -> None:
    if not APP.is_file():
        print(f"app.py not found next to {Path(__file__).name}")
        sys.exit(1)
    text = APP.read_text(encoding="utf-8")
    if "CODING_PROJECT_INSTRUCTIONS" in text:
        print("app.py already has the Coding Project patch. Nothing to do.")
        return

    APP.with_suffix(".py.bak").write_text(text, encoding="utf-8")
    print("Backup written to app.py.bak")

    # 1. Insert CODING_PROJECT_INSTRUCTIONS before THEME_COLORS.
    must_find(text, "THEME_COLORS = {", "THEME_COLORS anchor")
    text = text.replace(
        "THEME_COLORS = {",
        CODING_INSTRUCTIONS.strip() + "\n\n\nTHEME_COLORS = {",
        1,
    )

    # 2. Add write_files tool definition right after the write_file block.
    old_write_block = '''    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write a UTF-8 text file under the chosen workspace folder. Requires user approval.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["path", "content"],
            },
        },
    },'''
    must_find(text, old_write_block, "write_file tool block")
    text = text.replace(old_write_block, old_write_block + "\n" + WRITE_FILES_TOOL.rstrip(), 1)

    # 3. TOOL_MODES: add Coding project + include write_files.
    old_modes = '''    "Workspace files": frozenset(
        {"list_files", "read_file", "view_image", "write_file"}
    ),
    "Run command": frozenset({"run_command"}),
}'''
    new_modes = '''    "Workspace files": frozenset(
        {"list_files", "read_file", "view_image", "write_file", "write_files"}
    ),
    "Run command": frozenset({"run_command"}),
    "Coding project": frozenset(
        {
            "list_files",
            "read_file",
            "view_image",
            "write_file",
            "write_files",
            "run_command",
        }
    ),
}'''
    must_find(text, '"Workspace files": frozenset(', "TOOL_MODES block")
    if old_modes not in text:
        print("FAILED: TOOL_MODES block shape differs. Aborting.")
        sys.exit(1)
    text = text.replace(old_modes, new_modes, 1)

    # 4. Route the new mode's system prompt.
    old_fn = '''    if mode == "Workspace files":
        return (
            f"{system_prompt}\\n\\n"
            "Workspace file tool paths are relative to the selected workspace folder. "
            "Use '.' to list the workspace root, not '/'. Use relative paths for "
            "files and subfolders, and never access paths outside the workspace. "
            "Use list_files for directories; read_file and write_file require file "
            "paths. Answer capability questions directly when no file access is needed."
        )
    return system_prompt'''
    new_fn = '''    if mode == "Workspace files":
        return (
            f"{system_prompt}\\n\\n"
            "Workspace file tool paths are relative to the selected workspace folder. "
            "Use '.' to list the workspace root, not '/'. Use relative paths for "
            "files and subfolders, and never access paths outside the workspace. "
            "Use list_files for directories; read_file and write_file require file "
            "paths. Answer capability questions directly when no file access is needed."
        )
    if mode == "Coding project":
        return f"{system_prompt}\\n\\n{CODING_PROJECT_INSTRUCTIONS}"
    return system_prompt'''
    must_find(text, 'if mode == "Workspace files":', "system_prompt_for_mode")
    if old_fn not in text:
        print("FAILED: system_prompt_for_mode shape differs. Aborting.")
        sys.exit(1)
    text = text.replace(old_fn, new_fn, 1)

    # 5. Better tool descriptions so small local models actually use them.
    old_write = '"Write a UTF-8 text file under the chosen workspace folder. Requires user approval."'
    new_write = (
        '"Write a complete UTF-8 text file under the chosen workspace folder. '
        'Parent folders are created automatically. For multi-file projects prefer '
        'write_files. Requires user approval."'
    )
    must_find(text, old_write, "write_file description")
    text = text.replace(old_write, new_write, 1)

    old_run = '"Run a shell command from the chosen workspace folder. Requires user approval."'
    new_run = (
        '"Run a shell command from the chosen workspace folder (e.g. python3, pytest, pip, mkdir). '
        'Use this to test and verify coding projects. Requires user approval."'
    )
    must_find(text, old_run, "run_command description")
    text = text.replace(old_run, new_run, 1)

    # 6. APPROVAL_REQUIRED: single approval covers the whole write_files batch.
    old_approval = '''    "write_file",
    "run_command",
}'''
    new_approval = '''    "write_file",
    "write_files",
    "run_command",
}'''
    must_find(text, old_approval, "APPROVAL_REQUIRED block")
    text = text.replace(old_approval, new_approval, 1)

    # 7. write_file: auto-create parent dirs instead of raising.
    old_parent = '''            if not target.parent.is_dir():
                raise ValueError("The parent directory must already exist.")'''
    new_parent = '''            target.parent.mkdir(parents=True, exist_ok=True)'''
    must_find(text, old_parent, "write_file parent-dir check")
    text = text.replace(old_parent, new_parent, 1)

    # 8. write_files pre-approval validation (after the write_file block).
    old_pre = '''            approval_args = {**args, "resolved_path": str(target)}

        if name in APPROVAL_REQUIRED:'''
    new_pre = '''            approval_args = {**args, "resolved_path": str(target)}
        if name == "write_files":
            if self.workspace is None:
                raise ValueError("Choose a workspace folder before using file tools.")
            batch = args.get("files")
            if not isinstance(batch, list) or not batch:
                raise ValueError("write_files needs a non-empty 'files' list.")
            if len(batch) > 50:
                raise ValueError("write_files supports at most 50 files per call.")
            seen: dict[str, Path] = {}
            preview = []
            for entry in batch:
                if not isinstance(entry, dict):
                    raise ValueError("Each entry in 'files' must have 'path' and 'content'.")
                rel = str(entry.get("path", ""))
                if not rel or rel.startswith("/") or ".." in Path(rel).parts:
                    raise ValueError(f"Invalid file path in batch: {rel!r}.")
                dest = resolve_workspace_path(self.workspace, rel)
                if dest.is_dir():
                    raise ValueError(f"Batch path is a directory, not a file: {rel!r}.")
                if rel in seen:
                    raise ValueError(f"Duplicate path in batch: {rel!r}.")
                seen[rel] = dest
            approval_args = {
                "files": [
                    {"path": rel, "resolved_path": str(seen[rel])}
                    for rel in seen
                ],
            }

        if name in APPROVAL_REQUIRED:'''
    must_find(text, old_pre, "write_file approval_args block")
    text = text.replace(old_pre, new_pre, 1)

    # 9. Execution dispatch: include write_files alongside the other file tools.
    old_dispatch = '''        if name in {"list_files", "read_file", "view_image", "write_file"}:'''
    new_dispatch = '''        if name in {"list_files", "read_file", "view_image", "write_file", "write_files"}:'''
    must_find(text, old_dispatch, "file-tool dispatch")
    text = text.replace(old_dispatch, new_dispatch, 1)

    # 10. write_files execution (insert before the single-file write tail).
    old_tail = '''            content = str(args["content"])
            try:
                target.write_text(content, encoding="utf-8")'''
    new_tail = '''            if name == "write_files":
                written = []
                for entry in args["files"]:
                    rel = str(entry["path"])
                    dest = resolve_workspace_path(self.workspace, rel)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_text(str(entry["content"]), encoding="utf-8")
                    written.append(rel)
                return f"Wrote {len(written)} files: " + ", ".join(sorted(written)) + ".", None

            content = str(args["content"])
            try:
                target.write_text(content, encoding="utf-8")'''
    must_find(text, old_tail, "single-file write tail")
    text = text.replace(old_tail, new_tail, 1)

    # 11. Remember workspace approvals (reduces approval fatigue on big projects).
    old_init = "        self.remember_desktop_approvals = False"
    new_init = (
        "        self.remember_desktop_approvals = False\n"
        "        self.remember_workspace_approvals = False"
    )
    must_find(text, old_init, "remember_desktop_approvals init")
    text = text.replace(old_init, new_init, 1)

    old_actions = '''DESKTOP_COORDINATE_ACTIONS = {"click", "focus_window", "close_window"}'''
    new_actions = (
        '''DESKTOP_COORDINATE_ACTIONS = {"click", "focus_window", "close_window"}
WORKSPACE_ACTIONS = {"write_file", "write_files", "run_command"}'''
    )
    must_find(text, old_actions, "DESKTOP_COORDINATE_ACTIONS")
    text = text.replace(old_actions, new_actions, 1)

    old_req = '''    def _request_approval(self, name: str, args: dict) -> bool:
        if name in DESKTOP_ACTIONS and self.remember_desktop_approvals:
            return True'''
    new_req = '''    def _request_approval(self, name: str, args: dict) -> bool:
        if name in DESKTOP_ACTIONS and self.remember_desktop_approvals:
            return True
        if name in WORKSPACE_ACTIONS and self.remember_workspace_approvals:
            return True'''
    must_find(text, old_req, "_request_approval")
    text = text.replace(old_req, new_req, 1)

    old_check = '''        remember_desktop_approval = tk.BooleanVar(master=dialog, value=False)
        if name in DESKTOP_ACTIONS:'''
    new_check = '''        remember_desktop_approval = tk.BooleanVar(master=dialog, value=False)
        if name in DESKTOP_ACTIONS | WORKSPACE_ACTIONS:'''
    must_find(text, old_check, "approval checkbox condition")
    text = text.replace(old_check, new_check, 1)

    old_check_text = '''                text="Remember my approval for desktop actions until the app closes",'''
    new_check_text = '''                text="Remember my approval until the app closes",'''
    if old_check_text in text:
        text = text.replace(old_check_text, new_check_text, 1)

    old_finish = '''            if (
                approved
                and name in DESKTOP_ACTIONS
                and remember_desktop_approval.get()
            ):
                self.remember_desktop_approvals = True'''
    new_finish = '''            if approved and remember_desktop_approval.get():
                if name in DESKTOP_ACTIONS:
                    self.remember_desktop_approvals = True
                elif name in WORKSPACE_ACTIONS:
                    self.remember_workspace_approvals = True'''
    must_find(text, old_finish, "approval finish block")
    text = text.replace(old_finish, new_finish, 1)

    APP.write_text(text, encoding="utf-8")
    print("Patched app.py OK.")
    print("New: mode 'Coding project' + tool 'write_files' (multi-file, one approval).")
    print("Next: python3 -m py_compile app.py && python3 -m pytest -q")
    print("Then select Assistant mode -> 'Coding project', choose a workspace folder,")
    print("and ask Green Man to build. Use a coder model e.g. qwen2.5-coder:7b.")


if __name__ == "__main__":
    main()
