"""Check that every number in a deliverable comes from the executed analysis.

Usage:
    python tools/check_claims.py submission/ChurnLens_Report.pdf submission/ChurnLens_Presentation.pptx

Numbers are extracted from the document text (PDF via pdftotext/pypdf, PPTX via
python-pptx including speaker notes, Markdown as plain text). Each number must
appear in outputs/results.json or in the executed notebook outputs, in one of
the formats used for reporting (raw, percentage with 0-1 decimals, 1-2
decimals). Citation details and dates are listed in ALLOWED.
Exit code 1 if any number is unexplained.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import nbformat

ROOT = Path(__file__).resolve().parents[1]

# Numbers that are not analysis results: report date, dataset year, DOI prefix and the
# years, volumes and pages of the cited references, and the UCI dataset id 563. Everything else must be evidenced.
ALLOWED = {"2026", "2020", "10.24432", "563", "1927", "22", "158", "209", "212", "2011", "12", "2825", "2830",
           "2010", "56", "61", "2007", "9", "3", "90", "95"}


def team_ids() -> set[str]:
    """Student IDs from the git-ignored private/team.json: allowed in the private copies only."""
    sys.path.insert(0, str(ROOT / "tools"))
    from team import load_team, students
    return {str(s["id"]) for s in students(load_team())}


def document_text(path: Path) -> str:
    if path.suffix == ".pdf":
        from pypdf import PdfReader
        return "\n".join(page.extract_text() or "" for page in PdfReader(path).pages)
    if path.suffix == ".pptx":
        from pptx import Presentation
        parts = []
        for slide in Presentation(path).slides:
            for shape in slide.shapes:
                if shape.has_text_frame:
                    parts.append(shape.text_frame.text)
                if shape.has_table:
                    parts += [c.text for row in shape.table.rows for c in row.cells]
            if slide.has_notes_slide:
                parts.append(slide.notes_slide.notes_text_frame.text)
        return "\n".join(parts)
    return path.read_text(encoding="utf-8")


def evidence_numbers() -> set[str]:
    text = (ROOT / "outputs" / "results.json").read_text(encoding="utf-8")
    nb = nbformat.read(ROOT / "ChurnLens.ipynb", as_version=4)
    for cell in nb.cells:
        if cell.cell_type == "code":
            for out in cell.outputs:
                text += str(out.get("text", "")) + str(out.get("data", {}).get("text/plain", ""))
                text += str(out.get("data", {}).get("text/html", ""))
    found = set(re.findall(r"\d+(?:\.\d+)?", text.replace(",", "")))
    out = set(found)
    # Section numbers of the notebook's own headings (e.g. "2.10") and the Wilson z constant.
    for cell in nb.cells:
        if cell.cell_type == "markdown":
            out |= set(re.findall(r"^#+\s+(\d+(?:\.\d+)?)\s", cell.source, re.M))
        else:
            for z in re.findall(r"^Z\w*\s*=\s*(\d+\.\d+)", cell.source, re.M):
                out.add(f"{float(z):.2f}")
    for v in found:
        f = float(v)
        out |= {f"{f * 100:.1f}", f"{f * 100:.0f}", f"{f:.2f}", f"{f:.1f}", f"{f:.0f}"}
        if f == int(f):
            out.add(str(int(f)))
    return out


def check(path: Path, evidence: set[str]) -> list[str]:
    text = document_text(path).replace("−", "-")
    numbers = re.findall(r"(?<![\w.])\d[\d,]*(?:\.\d+)?", text)
    private = any(path.resolve().is_relative_to(ROOT / d) for d in ("submission", "private"))
    allowed = ALLOWED | (team_ids() if private else set())
    return sorted({n for n in numbers if n.replace(",", "") not in evidence | allowed})


def main(paths: list[str]) -> int:
    evidence = evidence_numbers()
    bad = 0
    for p in paths:
        missing = check(ROOT / p if not Path(p).is_absolute() else Path(p), evidence)
        status = "OK" if not missing else f"UNEXPLAINED {missing}"
        print(f"{p}: {status}")
        bad += bool(missing)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
