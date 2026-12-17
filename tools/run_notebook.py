"""Execute ChurnLens.ipynb top to bottom in a fresh kernel and save its outputs.

Usage (from any folder, with the project environment active):
    python tools/run_notebook.py

The run fails if any cell raises an error or if any output contains a local
absolute path. The notebook file is only overwritten after a clean run.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "ChurnLens.ipynb"
ABSOLUTE_PATH = re.compile(r"[A-Za-z]:[\\/]|/home/|/Users/")


def output_text(nb) -> str:
    parts = []
    for cell in nb.cells:
        for out in cell.get("outputs", []):
            parts.append(str(out.get("text", "")))
            for value in out.get("data", {}).values():
                if isinstance(value, str) and not value.startswith("iVBOR"):
                    parts.append(value)
    return "\n".join(parts)


def main() -> int:
    nb = nbformat.read(NOTEBOOK, as_version=4)
    client = NotebookClient(
        nb,
        timeout=600,
        kernel_name="python3",
        resources={"metadata": {"path": str(ROOT)}},
    )
    client.execute()  # raises CellExecutionError on the first failing cell

    leaks = sorted(set(ABSOLUTE_PATH.findall(output_text(nb))))
    if leaks:
        print(f"Absolute path fragments found in outputs: {leaks}", file=sys.stderr)
        return 1

    code_cells = [c for c in nb.cells if c.cell_type == "code"]
    nbformat.write(nb, NOTEBOOK)
    print(f"Executed {len(code_cells)} code cells without errors: {NOTEBOOK.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
