"""The executed notebook is clean, its outputs exist, and the environment matches the pins."""
import ast
import re
import sys
from importlib.metadata import version

import nbformat
from conftest import NOTEBOOK_PATH, ROOT

FIGURES = ["chart1_churn_rate_by_complaint.png", "chart2_share_of_churn_by_complaint.png",
           "chart3_no_complaint_churn_by_calls.png", "chart4_churn_by_tariff_and_tenure.png",
           "model_confusion_matrix.png", "model_capacity.png"]
IMPORT_TO_DIST = {"numpy": "numpy", "pandas": "pandas", "sklearn": "scikit-learn", "matplotlib": "matplotlib"}


def pins(path):
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([A-Za-z0-9_.-]+)==(\S+)$", line.strip())
        if m:
            out[m.group(1).lower()] = m.group(2)
    return out


def test_notebook_executed_without_errors():
    nb = nbformat.read(NOTEBOOK_PATH, as_version=4)
    code = [c for c in nb.cells if c.cell_type == "code"]
    assert len(code) == 46
    assert [c.execution_count for c in code] == list(range(1, len(code) + 1)), "run top to bottom once"
    assert not [o for c in code for o in c.outputs if o.output_type == "error"]


def test_notebook_outputs_have_no_absolute_paths():
    nb = nbformat.read(NOTEBOOK_PATH, as_version=4)
    text = "".join(str(o.get("text", "")) + str(o.get("data", {}).get("text/plain", ""))
                   for c in nb.cells if c.cell_type == "code" for o in c.outputs)
    assert not re.search(r"[A-Za-z]:[\\/]|/home/|/Users/", text)


def test_figures_exist():
    for name in FIGURES:
        path = ROOT / "outputs" / "figures" / name
        assert path.exists() and path.stat().st_size > 10_000, name


def test_installed_versions_match_pins():
    for dist, pinned in pins(ROOT / "requirements.txt").items():
        assert version(dist) == pinned, f"{dist}: installed {version(dist)}, pinned {pinned}"


def test_notebook_imports_are_stdlib_or_pinned():
    nb = nbformat.read(NOTEBOOK_PATH, as_version=4)
    pinned = pins(ROOT / "requirements.txt")
    modules = set()
    for cell in nb.cells:
        if cell.cell_type == "code":
            for node in ast.walk(ast.parse(cell.source)):
                if isinstance(node, ast.Import):
                    modules |= {a.name.split(".")[0] for a in node.names}
                elif isinstance(node, ast.ImportFrom):
                    modules.add(node.module.split(".")[0])
    for module in modules:
        assert module in sys.stdlib_module_names or IMPORT_TO_DIST.get(module) in pinned, module
    assert "seaborn" not in pinned and "seaborn" not in modules
