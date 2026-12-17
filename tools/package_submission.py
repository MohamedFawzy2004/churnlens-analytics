"""Build the academic submission folder and ZIP from an explicit allowlist, then scan the archive.

Usage (project environment active, after the notebook, report and slides are built):
    python tools/package_submission.py

Writes (both git-ignored):
    submission/ChurnLens_CSE322/      the folder that is zipped
    submission/ChurnLens_CSE322.zip   the file to upload

Only the files in ALLOWLIST are copied. Private notes, course instructions, tests, caches,
virtual environments and credentials can therefore never enter the package. The scan fails
(exit code 1) if the archive differs from the allowlist, the CSV hash changed, or any member
contains a local absolute path or the local user name.
"""
from __future__ import annotations

import hashlib
import io
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

from team import COMPLETE, load_team, presenter_names, students, team_status

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "submission"
PACKAGE = "ChurnLens_CSE322"
CSV_SHA256 = "90d5fb6bd1630cd4de4b4d28fcf8b4cb92a8f6ab7484605b0799d47386f7dbe1"

FIGURES = ["chart1_churn_rate_by_complaint.png", "chart2_share_of_churn_by_complaint.png",
           "chart3_no_complaint_churn_by_calls.png", "chart4_churn_by_tariff_and_tenure.png",
           "model_capacity.png", "model_confusion_matrix.png"]

# package path -> source path (relative to the project root)
ALLOWLIST = {
    "ChurnLens.ipynb": "ChurnLens.ipynb",
    "ChurnLens_Report.pdf": "submission/ChurnLens_Report.pdf",
    "ChurnLens_Presentation.pptx": "submission/ChurnLens_Presentation.pptx",
    "RUN_GUIDE.md": "RUN_GUIDE.md",
    "requirements.txt": "requirements.txt",
    "data/SOURCE.md": "data/SOURCE.md",
    "data/raw/Customer Churn.csv": "data/raw/Customer Churn.csv",
    "outputs/results.json": "outputs/results.json",
    "tools/check_source.py": "tools/check_source.py",
    "tools/run_notebook.py": "tools/run_notebook.py",
    **{f"outputs/figures/{f}": f"outputs/figures/{f}" for f in FIGURES},
}


def forbidden_markers() -> list[bytes]:
    """Byte strings that must not appear in any member: local paths and the user name."""
    home = Path.home()
    markers = {str(ROOT), ROOT.as_posix(), str(home), home.as_posix(), f"\\{home.name}\\", f"/{home.name}/"}
    return sorted({m.encode("utf-8") for m in markers} | {m.encode("utf-16-le") for m in markers})


def build(team: dict | None = None) -> Path:
    stage = OUT_DIR / PACKAGE
    if stage.is_symlink():
        raise ValueError("Submission folder must be a local directory.")
    for existing in stage.rglob("*"):
        if existing.is_symlink() or (existing.is_file() and existing.relative_to(stage).as_posix() not in ALLOWLIST):
            raise ValueError(f"Unexpected existing submission entry: {existing.relative_to(stage).as_posix()}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    archive = OUT_DIR / f"{PACKAGE}.zip"
    with tempfile.TemporaryDirectory(dir=OUT_DIR) as temp:
        candidate = Path(temp) / archive.name
        with zipfile.ZipFile(candidate, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for dest, src in sorted(ALLOWLIST.items()):
                if not (ROOT / src).is_file():
                    raise FileNotFoundError(f"Missing package input: {src}")
                zf.write(ROOT / src, f"{PACKAGE}/{dest}")
        problems = scan(candidate)
        if team_status(team)[0] == COMPLETE:
            problems.extend(check_team_documents(candidate, team))
        if problems:
            raise ValueError(f"Candidate archive failed verification: {'; '.join(problems)}")
        with zipfile.ZipFile(candidate) as zf:
            for dest in ALLOWLIST:
                target = stage / dest
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(f"{PACKAGE}/{dest}") as source, target.open("wb") as output:
                    shutil.copyfileobj(source, output)
        candidate.replace(archive)
    return archive


def scan(archive: Path) -> list[str]:
    problems = []
    with zipfile.ZipFile(archive) as zf:
        names = zf.namelist()
        expected = {f"{PACKAGE}/{d}" for d in ALLOWLIST}
        if set(names) != expected or len(names) != len(expected):
            problems.append(f"members differ from allowlist: extra {sorted(set(names) - expected)}, "
                            f"missing {sorted(expected - set(names))}")
        if zf.testzip() is not None:
            problems.append("archive CRC check failed")
        for name in names:
            parts = name.lower().split("/")
            if any(p in {"private", "brief", ".venv", "__pycache__", "tests", ".git"} or p.startswith(".env")
                   for p in parts):
                problems.append(f"forbidden path: {name}")
            data = zf.read(name)
            if name.endswith(".csv") and hashlib.sha256(data).hexdigest() != CSV_SHA256:
                problems.append("CSV hash differs from the original")
            # Office and PDF files are compressed internally; inspect the PPTX parts directly.
            blobs = [data]
            if name.endswith(".pptx"):
                with zipfile.ZipFile(io.BytesIO(data)) as inner:
                    blobs = [inner.read(n) for n in inner.namelist()]
            for blob in blobs:
                for marker in forbidden_markers():
                    if marker in blob:
                        problems.append(f"local path or user name in {name}")
                        break
    return problems


def check_team_documents(archive: Path, team: dict) -> list[str]:
    """Require the archived covers and notes to match the confirmed roster."""
    from pptx import Presentation
    from pypdf import PdfReader

    listed = students(team)
    with zipfile.ZipFile(archive) as zf:
        report = PdfReader(io.BytesIO(zf.read(f"{PACKAGE}/ChurnLens_Report.pdf")))
        deck = Presentation(io.BytesIO(zf.read(f"{PACKAGE}/ChurnLens_Presentation.pptx")))
        report_cover = " ".join((report.pages[0].extract_text() or "").split()).split("Executive summary", 1)[0]
        deck_cover = [line.strip() for shape in deck.slides[0].shapes if shape.name == "Team" and shape.has_text_frame
                      for line in shape.text_frame.text.splitlines()]

    problems = []
    expected_pdf = " · ".join(f"{s['name']} ({s['id']})" for s in listed)
    expected_cover = [f"{s['name']} · {s['id']}" for s in listed]
    if instructor := team.get("instructor"):
        expected_pdf += f" Instructor: {instructor}"
        expected_cover.append(f"Instructor: {instructor}")
    if not report_cover.rstrip().endswith(" ".join(expected_pdf.split())):
        problems.append("Rebuild the report for the confirmed team.")
    labels = [slide.notes_slide.notes_text_frame.text.split("\n", 1)[0] for slide in deck.slides]
    first, second = presenter_names(team).values()
    close = f"Presenters: {second}, then {first}" if first != second else f"Presenter: {first}"
    expected_speakers = {f"Presenter: {first}", f"Presenter: {second}"}
    if deck_cover != expected_cover or not labels or labels[-1] != close or set(labels[:-1]) != expected_speakers:
        problems.append("Rebuild the presentation for the confirmed team.")
    return problems


def main() -> int:
    team = load_team()
    try:
        archive = build(team)
    except (OSError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    problems = scan(archive)
    size_kb = archive.stat().st_size / 1024
    print(f"Wrote {archive.relative_to(ROOT).as_posix()} ({len(ALLOWLIST)} files, {size_kb:,.0f} KB)")
    for p in problems:
        print(f"FAIL: {p}", file=sys.stderr)
    if not problems:
        print("Archive scan passed: allowlist only, original CSV, no local paths or user name.")
    status, reason = team_status(team)
    if status == COMPLETE:
        print(f"Team details: {status} ({reason})")
    else:
        print(f"NOT READY TO SUBMIT: {status}. {reason} Then rebuild the report and slides and rerun this script.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
