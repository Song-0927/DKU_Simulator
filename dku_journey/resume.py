"""Build a read-only resume from a single simulation."""
from .catalog import COMMON_CORE, COURSES
from .model import ACTIVITY_LABELS, ATTRIBUTE_NAMES
from .planner import audit_major


def student_identity(student):
    scores = {key: getattr(student, key) for key in ATTRIBUTE_NAMES}
    if min(scores.values()) >= 75:
        return "The All-Rounder"
    if student.knowledge >= 80 and student.fitness < 30:
        return "The Burnout Scholar"
    if max(scores.values()) < 40:
        return "The Survival Expert"
    if max(scores.values()) < 85:
        return "The Explorer"
    titles = {"knowledge": "The Scholar", "experience": "The Innovator",
              "fitness": "The Athlete", "relationship": "The Connector"}
    return titles[max(scores, key=scores.get)]


def resume_sections(game):
    student = game.student
    last = game.session - 1
    audit = audit_major(game.major, game.completed, future_terms=0)
    core = len(set(COMMON_CORE.values()) & game.completed)
    sections = [
        ("Education", [
            "Duke Kunshan University • " + game.major,
            f"{game.tracked_credits:g} credits earned across {len(game.completed)} courses",
            f"Common Core completed: {core}/3 • Tracked major courses remaining: {audit.left}",
        ])
    ]
    term = game.exchange_semester
    if term and last >= term * 2:
        season = "Fall" if term == 5 else "Spring"
        lines = [f"Duke University • Junior {season} • Durham, North Carolina",
                 "Coursework: " + ", ".join(game.semester_courses[term])]
        totals = game.exchange_totals
        if totals:
            priorities = [ACTIVITY_LABELS[k] for k, v in totals.items() if v == max(totals.values())]
            lines.append(f"Most time spent on {' and '.join(priorities)} ({max(totals.values())} units each).")
        sections.append(("Exchange experience", lines))
    if game.project_outcome:
        status = "Credit pending a retake"
        if "INFOSCI 102" in game.completed:
            status = "Simulated grade B" if game.project_grade_cap else "Course completed"
        sections.append(("INFOSCI 102 • DKU Undergraduate Journey", [status, game.project_outcome]))
    activities = [f"{ACTIVITY_LABELS[key]}: {student.activity_totals[key]:g} units"
                  for key in ("research", "leadership", "social") if student.activity_totals.get(key)]
    if activities:
        sections.append(("Research and campus life", activities))
    if student.milestones:
        sections.append(("Milestones", [f"Session {ss}  •  {name}"
                                        for name, ss in student.milestones.items()]))
    sections.append((student_identity(student), [
        "   •   ".join(f"{key.title()} {getattr(student, key):g}/100" for key in ATTRIBUTE_NAMES),
        f"Effective study: {student.total_effective_study:.1f} units   •   Exercise: {student.activity_totals.get('exercise', 0):g} units",
    ]))
    if game.completed:
        sections.append(("Completed coursework", [COURSES[code].label for code in sorted(game.completed)]))
    return sections
