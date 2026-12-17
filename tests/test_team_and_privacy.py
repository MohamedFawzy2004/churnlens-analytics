"""Submission-compliance rule and personal-data privacy checks."""
import re
import subprocess
import zipfile

import build_report
import build_slides
import package_submission
import pytest
from conftest import ROOT
from pptx import Presentation
from team import AWAITING, COMPLETE, INVALID, MISSING, load_team, presenter_names, students, team_status

TEXT_SUFFIXES = {".py", ".md", ".txt", ".html", ".css", ".js", ".mjs", ".json", ".yml", ".ini", ".toml",
                 ".ipynb", ".gitignore", ".gitattributes", ".csv"}


def tracked_candidates() -> list:
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout.splitlines()
    return [ROOT / f for f in out]


def test_team_json_alone_is_not_complete():
    one = {"students": [{"name": "Test Student", "id": "T1"}]}
    assert team_status(None)[0] == MISSING
    assert team_status({"students": [{"name": "", "id": ""}]})[0] == MISSING
    assert team_status(one)[0] == AWAITING
    assert team_status({**one, "individual_submission_approved": "yes"})[0] == AWAITING
    assert team_status({**one, "individual_submission_approved": True})[0] == COMPLETE
    two = {"students": [{"name": "A", "id": "1"}, {"name": "B", "id": "2"}]}
    assert team_status(two)[0] == COMPLETE
    assert team_status({"students": [{"name": "A", "id": "1"}, {"name": "B", "id": ""}]})[0] == AWAITING
    assert team_status({"students": [{"name": None, "id": None}]})[0] == MISSING
    assert team_status({"students": [{"name": "A", "id": "1"}, {"name": "B", "id": 1}]})[0] == INVALID
    assert team_status({"students": [*two["students"], {"name": "C", "id": "3"}]})[0] == INVALID


def test_presenter_labels_never_invent_a_second_student():
    names = presenter_names({"students": [{"name": "Test Student", "id": "T1"}]})
    assert names["Student A"] == "Test Student"
    assert "to be confirmed" in names["Student B"]


@pytest.mark.parametrize(("mode", "first", "second"), [
    ("missing", "Student A", "Second team member (to be confirmed)"),
    ("pending", "Example One", "Second team member (to be confirmed)"),
    ("solo", "Example One", "Example One"),
    ("pair", "Example One", "Example Two"),
    ("public", None, None),
])
def test_generated_deck_presenter_notes(mode, first, second, tmp_path, monkeypatch):
    team = {"students": [{"name": "Example One", "id": "ID-ONE"}]}
    if mode == "pair":
        team["students"].append({"name": "Example Two", "id": "ID-TWO"})
    if mode == "solo":
        team["individual_submission_approved"] = True

    def local_team():
        if mode == "public":
            pytest.fail("public build must never read private team data")
        return None if mode == "missing" else team

    monkeypatch.setattr(build_slides, "load_team", local_team)
    deck = tmp_path / "slides.pptx"
    build_slides.build(deck, public=mode == "public")
    presentation = Presentation(deck)
    props = presentation.core_properties
    assert props.last_modified_by == props.author
    notes = [slide.notes_slide.notes_text_frame.text for slide in presentation.slides]
    assert all("my partner" not in script.lower() for script in notes)
    if mode == "public":
        assert all("Presenter:" not in script and "Presenters:" not in script for script in notes)
        assert all(token not in public_document_text(deck) for token in ("Example One", "ID-ONE", "Student B"))
        return

    expected = (first, first, second, second, first, first, second, second)
    assert [script.splitlines()[0] for script in notes[:-1]] == [f"Presenter: {name}" for name in expected]
    if mode == "solo":
        assert notes[-1].startswith(f"Presenter: {first}\n\n")
        assert notes[-1].count(first) == 1
        assert all("to be confirmed" not in script for script in notes)
    else:
        assert notes[-1].startswith(f"Presenters: {second}, then {first}\n\n")
    assert "The study limits are clear" in notes[-1]


def test_presenter_roles_distinguish_students_with_the_same_name():
    team = {"students": [{"name": "Example", "id": "A"}, {"name": "Example", "id": "B"}]}
    assert presenter_names(team) == {"Student A": "Example (Student A)", "Student B": "Example (Student B)"}


def test_team_identity_is_not_in_any_trackable_file():
    identities = students(load_team())
    if not identities:
        pytest.skip("private identity scan needs local team details")
    student_ids = [re.compile(rf"(?<!\w){re.escape(s['id'])}(?!\w)", re.IGNORECASE) for s in identities]
    names = [" ".join(s["name"].casefold().split()) for s in identities]
    for path in tracked_candidates():
        if path.suffix.lower() in TEXT_SUFFIXES or path.name in TEXT_SUFFIXES:
            text = path.read_text(encoding="utf-8", errors="ignore")
        elif path.suffix.lower() in {".pdf", ".pptx"}:
            text = public_document_text(path)
        else:
            continue
        assert not any(pattern.search(text) for pattern in student_ids), f"student ID found in {path.name}"
        normalized = " ".join(text.casefold().split())
        assert not any(name in normalized for name in names), f"student name found in {path.name}"


def public_document_text(path) -> str:
    if path.suffix == ".pdf":
        from pypdf import PdfReader
        pdf = PdfReader(path)
        return "\n".join([str(pdf.metadata), *(page.extract_text() or "" for page in pdf.pages)])
    deck = Presentation(path)
    props = deck.core_properties
    parts = [props.author, props.last_modified_by, props.title, props.subject, props.keywords, props.comments]
    for slide in deck.slides:
        parts += [s.text_frame.text for s in slide.shapes if s.has_text_frame]
        parts.append(slide.notes_slide.notes_text_frame.text)
    return "\n".join(parts)


def test_private_files_are_git_ignored():
    for rel in ("private/team.json", "submission/ChurnLens_Report.pdf", "submission/ChurnLens_Presentation.pptx"):
        result = subprocess.run(["git", "check-ignore", "-q", rel], cwd=ROOT)
        assert result.returncode == 0, f"{rel} is not git-ignored"


def test_rejected_candidate_archive_preserves_previous_package(tmp_path, monkeypatch):
    root = tmp_path
    out = root / "submission"
    out.mkdir()
    (root / "source.txt").write_text("candidate", encoding="utf-8")
    previous = out / f"{package_submission.PACKAGE}.zip"
    previous.write_bytes(b"previous archive")
    monkeypatch.setattr(package_submission, "ROOT", root)
    monkeypatch.setattr(package_submission, "OUT_DIR", out)
    monkeypatch.setattr(package_submission, "ALLOWLIST", {"target.txt": "source.txt"})
    monkeypatch.setattr(package_submission, "scan", lambda _: ["test scan rejection"])
    with pytest.raises(ValueError, match="test scan rejection"):
        package_submission.build()
    assert previous.read_bytes() == b"previous archive"


@pytest.mark.parametrize("pair", [False, True])
def test_package_checks_generated_documents_for_confirmed_roster(tmp_path, monkeypatch, pair):
    team = {"students": [{"name": "Example One", "id": "ID-ONE"}], "instructor": "Example Instructor"}
    if pair:
        team["students"].append({"name": "Example Two", "id": "ID-TWO"})
    else:
        team["individual_submission_approved"] = True
    for generator in (build_report, build_slides):
        monkeypatch.setattr(generator, "load_team", lambda: team)
    report = tmp_path / "ChurnLens_Report.pdf"
    slides = tmp_path / "ChurnLens_Presentation.pptx"
    build_report.build(report, public=False)
    build_slides.build(slides, public=False)
    archive = tmp_path / "package.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        for doc in (report, slides):
            zf.write(doc, f"{package_submission.PACKAGE}/{doc.name}")
    assert package_submission.check_team_documents(archive, team) == []
    team["students"][0]["id"] = "ID-CHANGED"
    assert len(package_submission.check_team_documents(archive, team)) == 2
