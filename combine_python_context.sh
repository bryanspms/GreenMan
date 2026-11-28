#!/bin/bash
# Combine Python project files into a single file for AI consumption
# VS Code / Python equivalent of the Unity combiner
#
# Usage (run from your project root in the VS Code terminal):
#   chmod +x combine_python_context.sh
#   ./combine_python_context.sh
#   ./combine_python_context.sh MyProject_FullContext.txt
#
# Output defaults to: PythonProject_FullContext.txt in the current directory

OUTPUT="${1:-PythonProject_FullContext.txt}"
# Get just the filename so we can exclude it from the search
OUTPUT_BASENAME=$(basename "$OUTPUT")

find . -type d \( \
    -name ".git" -o \
    -name "__pycache__" -o \
    -name ".venv" -o \
    -name "venv" -o \
    -name "env" -o \
    -name ".tox" -o \
    -name ".pytest_cache" -o \
    -name ".mypy_cache" -o \
    -name ".ruff_cache" -o \
    -name "node_modules" -o \
    -name "dist" -o \
    -name "build" -o \
    -name "*.egg-info" -o \
    -name ".idea" -o \
    -name "htmlcov" -o \
    -name ".coverage*" \
  \) -prune -o -type f \( \
    -name "*.py" -o \
    -name "*.pyi" -o \
    -name "*.pyx" -o \
    -name "requirements*.txt" -o \
    -name "requirements*.in" -o \
    -name "pyproject.toml" -o \
    -name "setup.py" -o \
    -name "setup.cfg" -o \
    -name "Pipfile" -o \
    -name "Pipfile.lock" -o \
    -name "poetry.lock" -o \
    -name "environment.yml" -o \
    -name "conda*.yml" -o \
    -name "tox.ini" -o \
    -name "pytest.ini" -o \
    -name ".flake8" -o \
    -name "mypy.ini" -o \
    -name "ruff.toml" -o \
    -name ".ruff.toml" -o \
    -name "Dockerfile*" -o \
    -name "docker-compose*.yml" -o \
    -name "docker-compose*.yaml" -o \
    -name "Makefile" -o \
    -name "*.cfg" -o \
    -name "*.ini" -o \
    -name "*.json" -o \
    -name "*.yaml" -o \
    -name "*.yml" -o \
    -name "*.toml" -o \
    -name ".env.example" -o \
    -name "README*" -o \
    -name "*.md" \
  \) -not -name "$OUTPUT_BASENAME" -print0 | sort -z | xargs -0 -I {} sh -c 'echo "=== FILE: {} ==="; cat "{}"; echo ""' > "$OUTPUT"

echo "Done! Combined context written to: $OUTPUT"
