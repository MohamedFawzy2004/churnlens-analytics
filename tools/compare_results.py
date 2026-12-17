"""Compare a freshly generated results.json with a reference copy.

Usage:
    python tools/compare_results.py CANDIDATE [REFERENCE]

REFERENCE defaults to outputs/results.json. Counts (integers), strings, booleans and
keys must match exactly; floating-point values may differ by at most 2e-6. The notebook
stores values rounded to 6 decimals, so a last-digit rounding difference between
operating systems or BLAS builds is 1e-6 plus binary representation error; 2e-6 allows
exactly that one unit and is far below the 0.1 percentage-point precision used anywhere
in the report, slides or dashboard.
On the same machine, two runs are byte-identical (see tests/test_reproducibility.py).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "outputs" / "results.json"
TOLERANCE = 2e-6


def compare(candidate, reference, path: str = "$", tol: float = TOLERANCE) -> list[str]:
    """Return a list of human-readable differences (empty when the two values agree)."""
    if isinstance(reference, bool) or isinstance(candidate, bool):
        return [] if candidate is reference else [f"{path}: {candidate!r} != {reference!r}"]
    if isinstance(reference, (int, float)) and isinstance(candidate, (int, float)):
        if isinstance(reference, int) or isinstance(candidate, int):
            if type(candidate) is not type(reference):
                return [f"{path}: type {type(candidate).__name__} != {type(reference).__name__}"]
            return [] if candidate == reference else [f"{path}: {candidate} != {reference}"]
        return [] if abs(candidate - reference) <= tol else [f"{path}: {candidate!r} != {reference!r}"]
    if type(candidate) is not type(reference):
        return [f"{path}: type {type(candidate).__name__} != {type(reference).__name__}"]
    if isinstance(reference, dict):
        problems = []
        for key in sorted(set(candidate) ^ set(reference)):
            problems.append(f"{path}.{key}: present in only one file")
        for key in sorted(set(candidate) & set(reference)):
            problems += compare(candidate[key], reference[key], f"{path}.{key}", tol)
        return problems
    if isinstance(reference, list):
        if len(candidate) != len(reference):
            return [f"{path}: length {len(candidate)} != {len(reference)}"]
        problems = []
        for i, (c, r) in enumerate(zip(candidate, reference, strict=True)):
            problems += compare(c, r, f"{path}[{i}]", tol)
        return problems
    return [] if candidate == reference else [f"{path}: {candidate!r} != {reference!r}"]


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not 1 <= len(args) <= 2:
        print(__doc__, file=sys.stderr)
        return 2
    candidate = json.loads(Path(args[0]).read_text(encoding="utf-8"))
    reference = json.loads(Path(args[1] if len(args) == 2 else REFERENCE).read_text(encoding="utf-8"))
    problems = compare(candidate, reference)
    if problems:
        print(f"{len(problems)} difference(s) from the reference results:", file=sys.stderr)
        for line in problems[:50]:
            print("  " + line, file=sys.stderr)
        return 1
    print(f"Results match the reference (counts exact, rates within {TOLERANCE:g}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
