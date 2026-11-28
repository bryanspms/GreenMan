"""Update test_app.py expectations for Coding Project patch.
Run from GreenMan folder:  .venv/bin/python patch_coding_tests.py
Then: .venv/bin/python -m pytest test_app.py -q
"""
from pathlib import Path
p = Path("test_app.py")
t = p.read_text()
orig = t

t = t.replace(
    '''            "Workspace files": {
                "list_files",
                "read_file",
                "view_image",
                "write_file",
            },
            "Run command": {"run_command"},''',
    '''            "Workspace files": {
                "list_files",
                "read_file",
                "view_image",
                "write_file",
                "write_files",
            },
            "Run command": {"run_command"},
            "Coding project": {
                "list_files",
                "read_file",
                "view_image",
                "write_file",
                "write_files",
                "run_command",
            },'''
)

t = t.replace(
    '''            {"list_files", "read_file", "write_file"},''',
    '''            {"list_files", "read_file", "write_file", "write_files"},'''
)

if t == orig:
    print("No changes made - test_app.py shape differs. Paste your test_tool_modes failure and I will adapt it.")
else:
    p.write_text(t)
    print("test_app.py expectations updated.")
