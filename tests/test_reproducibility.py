"""Two clean runs in fresh folders give byte-identical results (slow: about 1 minute per run)."""
import hashlib
import json
import shutil

import nbformat
import pytest
from compare_results import compare
from conftest import CSV_PATH, NOTEBOOK_PATH, RESULTS_PATH
from nbclient import NotebookClient


def run_copy(folder):
    (folder / "data" / "raw").mkdir(parents=True)
    shutil.copy2(CSV_PATH, folder / "data" / "raw" / CSV_PATH.name)
    nb = nbformat.read(NOTEBOOK_PATH, as_version=4)
    NotebookClient(nb, timeout=600, kernel_name="python3", resources={"metadata": {"path": str(folder)}}).execute()
    return (folder / "outputs" / "results.json").read_bytes()


@pytest.mark.slow
def test_two_runs_are_identical(tmp_path):
    first = run_copy(tmp_path / "run 1 (copy)")
    second = run_copy(tmp_path / "run 2 (copy)")
    assert hashlib.sha256(first).hexdigest() == hashlib.sha256(second).hexdigest(), "two runs are byte-identical"
    # Against the committed file: counts exact, rates within one unit of the 6th decimal
    # (robust to another operating system or BLAS build).
    assert compare(json.loads(first), json.loads(RESULTS_PATH.read_bytes())) == []
