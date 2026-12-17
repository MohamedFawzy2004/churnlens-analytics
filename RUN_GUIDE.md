# ChurnLens: how to run the project

ChurnLens is the CSE322 Big Data Analytics 1 final project. It asks which customers a complaints-only retention strategy would miss, using the public UCI Iranian Churn dataset and one scikit-learn `LogisticRegression`.

## What is in this folder

| Path | Contents |
|---|---|
| `ChurnLens.ipynb` | The analysis notebook, already executed (outputs visible without running) |
| `ChurnLens_Report.pdf` | Project report |
| `ChurnLens_Presentation.pptx` | Presentation slides with speaker notes |
| `data/raw/Customer Churn.csv` | Original dataset, unmodified |
| `data/SOURCE.md` | Dataset citation, licence (CC BY 4.0) and SHA-256 |
| `outputs/results.json` | Every reported number, written by the notebook |
| `outputs/figures/` | The six charts, written by the notebook |
| `tools/check_source.py` | Read-only check that the CSV is the original file |
| `tools/run_notebook.py` | Re-executes the whole notebook in a fresh kernel |
| `requirements.txt` | Exact package versions |

## Requirements

- Python 3.14 (tested with Python 3.14.7, CPU only, on Windows 11).
- About 370 MB of disk space for the virtual environment.
- No internet access is needed after the packages are installed.

## Run on Windows (PowerShell)

Open PowerShell in this folder, then run:

```powershell
py -3.14 -m venv .venv
```

```powershell
.\.venv\Scripts\Activate.ps1
```

```powershell
python -m pip install -r requirements.txt
```

```powershell
python tools/check_source.py
```

```powershell
python tools/run_notebook.py
```

If PowerShell blocks the activation script, run `Set-ExecutionPolicy -Scope Process Bypass` in the same window first. If you use [uv](https://docs.astral.sh/uv/), `uv venv --python 3.14` and `uv pip install -r requirements.txt` replace the first and third steps.

## Run on macOS or Linux

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python tools/check_source.py
python tools/run_notebook.py
```

## Expected output

`python tools/check_source.py` starts with:

```text
UCI 563 | original CSV verified by SHA-256
3,150 rows | 14 columns
```

`python tools/run_notebook.py` takes about 10–30 seconds and ends with:

```text
Executed 46 code cells without errors: ChurnLens.ipynb
```

On Windows the kernel may also print a `RuntimeWarning` about the Proactor event loop and a warning that the kernel runs over TCP without encryption. Both come from the local Jupyter kernel and are harmless: the kernel only listens on this computer.

The run rewrites `ChurnLens.ipynb`, `outputs/results.json` and the six PNG files in `outputs/figures/`. The analysis is deterministic (fixed seed 42), so `outputs/results.json` is identical byte for byte after every run.

## Open the notebook interactively

With the environment active, the notebook opens in VS Code (select the `.venv` interpreter as the kernel) or in Jupyter if it is installed separately (`python -m pip install notebook`, then `jupyter notebook ChurnLens.ipynb`). Run all cells from the top. The notebook reads only `data/raw/Customer Churn.csv`, using paths relative to this folder.

## Troubleshooting

| Message | Fix |
|---|---|
| `Source file differs from the original UCI CSV` | The CSV was changed (for example its line endings by a Git client). Restore the original file from the archive. |
| `No such kernel named python3` | Install the requirements into the active environment; `ipykernel` provides the kernel. |
| `ModuleNotFoundError` | The environment is not active, or `pip install -r requirements.txt` was skipped. |
