"""Save a planner draft in the existing saved_plan.json format."""

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from .catalog import BULLETIN_YEAR, COURSES, MAJORS, TOTAL_SEMESTERS, canonical

PLAN_FILE = Path(__file__).resolve().parent.parent / "saved_plan.json"
VALID_STATUSES = ("Completed", "In progress")

def load_plan(path=PLAN_FILE):
    try:
        with Path(path).open(encoding="utf-8") as file:
            draft = json.load(file)
    except FileNotFoundError:
        return None
    if not isinstance(draft, dict):
        raise ValueError("The saved plan is not an object.")
    if draft.get("bulletin_year") != BULLETIN_YEAR or draft.get("major") not in MAJORS:
        raise ValueError("The saved plan refers to an unsupported bulletin year or major.")
    future_terms = draft.get("semesters_left")
    if type(future_terms) is not int or not 0 <= future_terms <= TOTAL_SEMESTERS:
        raise ValueError("The saved plan must have 0 to 8 future semesters.")
    if not isinstance(draft.get("courses"), dict):
        raise ValueError("The saved plan has no course-status table.")
    statuses = {}
    for original, status in draft["courses"].items():
        code = canonical(original)
        if code in COURSES and status in VALID_STATUSES:
            if statuses.get(code) != "Completed":
                statuses[code] = status
    draft["courses"] = statuses
    return draft

def save_plan(draft, path=PLAN_FILE):
    path = Path(path)
    temporary_path = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
            temporary_path = Path(file.name)
            json.dump(draft, file, indent=2, ensure_ascii=False)
            file.write("\n")
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
