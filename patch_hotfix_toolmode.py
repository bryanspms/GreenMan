"""Hotfix for AttributeError: tool_mode / remember_* missing in tests.
Tests build DesktopAgent.__new__ without full __init__, so direct
self.tool_mode / self.remember_* access crashes.
Run: .venv/bin/python patch_hotfix_toolmode.py
"""
from pathlib import Path
app = Path("app.py")
t = app.read_text()
orig = t

t = t.replace(
    "        if name in DESKTOP_ACTIONS and self.remember_desktop_approvals:",
    "        if name in DESKTOP_ACTIONS and getattr(self, \"remember_desktop_approvals\", False):"
)
t = t.replace(
    "        if name in WORKSPACE_ACTIONS and self.remember_workspace_approvals:",
    "        if name in WORKSPACE_ACTIONS and getattr(self, \"remember_workspace_approvals\", False):"
)

# _record_approved_action source=self.tool_mode.get() crashes when tool_mode mock is missing
old_source = "                source=self.tool_mode.get(),"
if old_source in t:
    t = t.replace(old_source,
        "                source=getattr(getattr(self, \"tool_mode\", None), \"get\", lambda: \"Coding project\")(),")

# remember flags set in finish(): guard with hasattr via getattr
old_finish = """            if approved and remember_desktop_approval.get():
                if name in DESKTOP_ACTIONS:
                    self.remember_desktop_approvals = True
                elif name in WORKSPACE_ACTIONS:
                    self.remember_workspace_approvals = True"""
if old_finish in t:
    # setattr is safe even if attr never existed, no change needed
    pass
else:
    # fallback for original (pre-coding-patch) shape
    old2 = """            if (
                approved
                and name in DESKTOP_ACTIONS
                and remember_desktop_approval.get()
            ):
                self.remember_desktop_approvals = True"""
    if old2 in t:
        t = t.replace(old2,
            "            if approved and remember_desktop_approval.get() and name in DESKTOP_ACTIONS:\n                self.remember_desktop_approvals = True")

if t == orig:
    print("No changes - shapes differ. Run: sed -n '5620,5645p' app.py and paste output.")
else:
    app.write_text(t)
    print("Hotfix applied. Re-run:")
    print("  .venv/bin/python -m py_compile app.py")
    print("  .venv/bin/python -m pytest test_app.py::ToolCallResponseTests::test_workspace_reads_and_writes_files_with_approval -v")
