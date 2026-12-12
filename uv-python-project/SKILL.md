---
name: uv-python-project
description: >-
  Use this skill whenever creating a new Python project, managing dependencies,
  configuring virtual environments, or running Python scripts/tests. Enforces using
  `uv` instead of pip, poetry, conda, or raw python commands.
---

# Modern Python Project Management with `uv`

Always use `uv` for Python environment, dependency, and script execution tasks. Never use `pip install`, `python -m venv`, or bare `python` / `pytest` commands directly.

## 1. Project Initialization

Choose the appropriate project structure based on user needs:
- **Installable Library / Structured Project (`src/` layout, Recommended for debugging with notebooks)**:
  ```bash
  uv init --package <project-name>
  ```
  *(Note: `--package` configures `[build-system]` so that `src/<package_name>` is automatically installed in editable mode inside the `uv` environment, allowing notebooks and tests to import from `<package_name>` without `sys.path` hacks.)*
- **Simple Application / Scripts**:
  ```bash
  uv init <project-name>
  ```

Recommended directory layout for interactive debugging & development:
```text
<project-name>/
├── pyproject.toml
├── uv.lock
├── src/<package_name>/   # Core reusable source code
├── notebooks/            # Marimo interactive debugging notebooks (.py)
└── tests/                # Pytest test suite
```

## 2. Dependency Management

- **Add production dependencies**:
  ```bash
  uv add <package>
  ```
- **Add development/debugging tools** (e.g., marimo, pytest, ruff):
  ```bash
  uv add --dev marimo pytest ruff
  ```
- **Remove a dependency**:
  ```bash
  uv remove <package>
  ```
- **Sync environment with lockfile**:
  ```bash
  uv sync
  ```

## 3. Running Code & Tools

Always prefix execution commands with `uv run` so they execute inside the project's isolated virtual environment:
- Run a script: `uv run python path/to/script.py`
- Run tests: `uv run pytest`
- Run linter/formatter: `uv run ruff check .` / `uv run ruff format .`

## 4. Standalone Single-File Scripts (PEP 723)

When creating a standalone script or scratch notebook outside a full project, declare dependencies inline instead of modifying global environments:
```bash
uv add --script script.py numpy pandas
uv run script.py
```
