---
name: marimo-interactive-debug
description: >-
  Use this skill when creating, editing, or debugging Marimo reactive notebooks (.py),
  setting up interactive debugging sessions for Python code, inspecting data pipelines,
  or converting scripts/Jupyter notebooks into Marimo notebooks.
---

# Interactive Python Debugging with Marimo & `uv`

Marimo notebooks are pure Python (`.py`) files modeled as a reactive Directed Acyclic Graph (DAG) of cells.

## 1. Launching & Live Co-Editing (`--watch`)

When setting up an interactive debugging session with the user:
1. Ensure `marimo` is installed in the `uv` environment:
   ```bash
   uv add --dev marimo
   ```
2. Launch (or instruct the user to launch) the Marimo server with `--watch` so external file edits made by the agent immediately hot-reload in the user's browser:
   ```bash
   uv run marimo edit --watch notebooks/debug_session.py
   ```
   *(If running as a background daemon task for the user, use `--headless` or let the user open the printed URL in their browser.)*
3. For standalone single-file notebooks with PEP 723 inline dependencies (`# /// script`), use `--sandbox`:
   ```bash
   uvx marimo edit --sandbox --watch notebook.py
   ```

## 2. Marimo Notebook Structure & Strict DAG Rules

Every Marimo file must follow this structure:
```python
import marimo

__generated_with = "0.11.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    return (mo,)


@app.cell
def _(mo):
    slider = mo.ui.slider(1, 100, value=10, label="Sample Size")
    slider
    return (slider,)


@app.cell
def _(mo, slider):
    # Reactive cell: automatically re-runs when `slider.value` changes
    mo.md(f"Current value is **{slider.value}**")
    return


if __name__ == "__main__":
    app.run()
```

### Critical Rules When Writing Marimo Cells (Avoid DAG Errors!)
1. **No Duplicate Global Variable Definitions**: A global variable name can only be defined (`return (var,)`) in **ONE** cell across the entire notebook.
2. **Prefix Local Temporary Variables with `_`**: Variables prefixed with an underscore (e.g., `_i`, `_df_temp`, `_fig`, `_ax`) are cell-local and will not pollute the DAG or cause variable collision errors.
3. **Match Function Arguments & Return Tuples**:
   - Any global variable from another cell referenced inside a cell must be listed in that cell's `def _(var1, var2):` parameters.
   - Any variable created in a cell that other cells need must be returned as a tuple at the end of the cell (e.g., `return (result,)` or `return a, b`). Note the trailing comma for single-element tuples!
4. **Avoid Cross-Cell Mutation**: Do not mutate a variable in one cell (e.g., `df["new_col"] = 1` or `my_list.append(x)`) if it was defined in another cell. Either perform the mutation in the defining cell or create a new variable name.
5. **Display Cell Output**: In Marimo, the **last expression** of a cell is rendered as its visual output (similar to Jupyter). Place `mo.md(...)`, `mo.ui.table(...)`, plots, or `mo.hstack(...)` / `mo.vstack(...)` on the line immediately before `return`.

## 3. Useful Interactive Debugging Patterns

- **Interactive Parameter Tuning**: Use `mo.ui.slider`, `mo.ui.dropdown`, `mo.ui.checkbox`, or `mo.ui.dictionary` to expose algorithm parameters for live visual inspection.
- **Data Inspection**: Wrap DataFrames or lists of dicts with `mo.ui.table(data)` or `mo.ui.dataframe(df)` for interactive filtering, sorting, and row selection (`table.value`).
- **On-Demand Expensive Computation**: Use `mo.ui.run_button()` and `mo.stop(not run_btn.value, mo.md("Click Run to execute"))` to prevent heavy cells from re-running on every slider drag.
- **Post-Mortem / Interactive Breakpoints**: In a terminal session (`uv run marimo edit`), standard `breakpoint()` inside a cell drops into `pdb` in the terminal running Marimo.

## 4. Verification Workflow (Mandatory After Editing)

Whenever you create or edit a Marimo `.py` notebook, **always verify it before finishing**:
1. **Static DAG & Lint Check**:
   ```bash
   uv run marimo check --fix path/to/notebook.py
   ```
   *(Note: `marimo check --fix` automatically repairs cell function parameter lists and `return (...)` signatures if you added or removed variables!)*
2. **Headless Execution Check**:
   Run the notebook as a regular Python script to verify all cells execute top-to-bottom without runtime exceptions:
   ```bash
   uv run python path/to/notebook.py
   ```
