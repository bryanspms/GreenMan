"""Fix KeyError 'path' for write_files (patch_coding_mode.py bug).
Run: .venv/bin/python patch_fix_writefiles_path.py
"""
from pathlib import Path
import py_compile

app = Path("app.py")
t = app.read_text()
orig = t

old = """        if name in {"list_files", "read_file", "view_image", "write_file", "write_files"}:
            if self.workspace is None:
                raise ValueError("Choose a workspace folder before using file tools.")
            if target is None:
                target = resolve_workspace_path(self.workspace, str(args["path"]))"""

new = """        if name in {"list_files", "read_file", "view_image", "write_file", "write_files"}:
            if self.workspace is None:
                raise ValueError("Choose a workspace folder before using file tools.")
            if target is None:
                if name == "write_files":
                    target = self.workspace
                else:
                    target = resolve_workspace_path(self.workspace, str(args["path"]))"""

if old in t:
    t = t.replace(old, new, 1)
    tmp = app.with_suffix(".tmp_test.py")
    tmp.write_text(t)
    try:
        py_compile.compile(str(tmp), doraise=True)
        app.write_text(t)
        print("Fixed write_files KeyError 'path'. Run:")
        print("  .venv/bin/python -m py_compile app.py")
    finally:
        try:
            tmp.unlink()
        except Exception:
            pass
else:
    print("Pattern not found - already fixed or shape differs.")
    print("Run: grep -n 'if target is None' app.py and paste output.")
