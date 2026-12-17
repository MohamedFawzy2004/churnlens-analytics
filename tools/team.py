"""Team details for the private academic copies, and the submission-compliance rule.

The details live only in private/team.json, which is git-ignored and never enters the public
report, slides, dashboard or README. A team.json file alone does not make the package ready:
the course requires pairs, so the team is complete only when two students are listed with a
name and an ID, or when an individual submission has been approved
("individual_submission_approved": true).
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEAM_FILE = ROOT / "private" / "team.json"
REQUIRED_STUDENTS = 2

COMPLETE = "COMPLETE"
AWAITING = "AWAITING TEAM-COMPLIANCE CONFIRMATION"
MISSING = "MISSING TEAM DETAILS"
INVALID = "INVALID TEAM DETAILS"


def load_team(path: Path = TEAM_FILE) -> dict | None:
    """Return the team details, or None if the file does not exist."""
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def students(team: dict | None) -> list[dict]:
    """Students that have both a non-empty name and a non-empty ID."""
    if not team:
        return []
    listed = []
    for student in team.get("students") or []:
        if not isinstance(student, dict):
            continue
        name, student_id = student.get("name"), student.get("id")
        if isinstance(name, str) and name.strip() and type(student_id) in (str, int):
            if clean_id := str(student_id).strip():
                listed.append({"name": name.strip(), "id": clean_id})
    return listed


def team_status(team: dict | None) -> tuple[str, str]:
    """Return (status, reason). Only COMPLETE means the package may be submitted."""
    listed = students(team)
    if not listed:
        return MISSING, "No student with a name and an ID in private/team.json."
    if len(listed) > REQUIRED_STUDENTS or len({s["id"].casefold() for s in listed}) != len(listed):
        return INVALID, "List at most two distinct student IDs in private/team.json."
    if len(listed) == REQUIRED_STUDENTS:
        return COMPLETE, f"{len(listed)} students listed."
    if team.get("individual_submission_approved") is True:
        return COMPLETE, "Individual submission approved."
    return AWAITING, (f"{len(listed)} of {REQUIRED_STUDENTS} students listed and individual submission "
                      "not approved: confirm a second student or record the approval in private/team.json.")


def presenter_names(team: dict | None) -> dict[str, str]:
    """Map the script's presenter labels to the listed students (private copies only)."""
    listed = students(team)
    first = listed[0]["name"] if listed else "Student A"
    if len(listed) == 1 and team_status(team)[0] == COMPLETE:
        return {"Student A": first, "Student B": first}
    second = "Second team member (to be confirmed)"
    if len(listed) == REQUIRED_STUDENTS and team_status(team)[0] == COMPLETE:
        second = listed[1]["name"]
        if first == second:
            return {"Student A": f"{first} (Student A)", "Student B": f"{second} (Student B)"}
    return {"Student A": first, "Student B": second}
