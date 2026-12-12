"""Degree audit and term scheduling shared by the planner and the game."""

from dataclasses import dataclass
from itertools import combinations, product
from fractions import Fraction

from .catalog import (
    ANTI_REQUISITES, COMMON_CORE, COREQUISITES, COURSES, EARLIEST_TERM,
    MAJORS, PREREQUISITES, SIMULATION_COURSES, TERM_CREDIT_LIMIT,
    TERM_CREDIT_TARGET, TOTAL_SEMESTERS, canonical,
)

def normalized(codes):
    return {canonical(code) for code in codes}

def credits(codes):
    return sum(COURSES[code].credits for code in codes)

def difficulty(codes):
    return sum(COURSES[code].workload for code in codes)

def missing_groups(code, completed, current=()):
    with_current = set(completed) | set(current)
    prerequisite_gaps = [group for group in PREREQUISITES.get(code, ()) if not set(group) & completed]
    corequisite_gaps = [group for group in COREQUISITES.get(code, ()) if not set(group) & with_current]
    return (*prerequisite_gaps, *corequisite_gaps)

def conflicts(code, completed, current=()):
    forbidden = ANTI_REQUISITES.get(code, ())
    return (set(forbidden) & (set(completed) | set(current))) | {
        other for other in current if code in ANTI_REQUISITES.get(other, ())
    }

def core_for_term(term, completed):
    return next(
        (code for due, code in COMMON_CORE.items() if due <= term and code not in completed),
        None,
    )

def registration_problem(term, completed, codes, *, require_core=True):
    if len(set(codes)) != len(codes):
        return "Remove duplicate courses."
    selected = set(codes)
    unknown = selected - SIMULATION_COURSES
    if unknown:
        return "This simulation has no enrollment rules for " + ", ".join(sorted(unknown)) + "."
    if selected & completed:
        return "Already completed: " + ", ".join(sorted(selected & completed)) + "."
    if credits(codes) > TERM_CREDIT_LIMIT:
        return f"The simulation allows up to {TERM_CREDIT_LIMIT} credits per semester."
    if require_core:
        core = core_for_term(term, completed)
        if core and core not in selected:
            return f"Keep {core} on this semester's schedule."
    for code in codes:
        if EARLIEST_TERM.get(code, 1) > term:
            return f"{code} first becomes available in semester {EARLIEST_TERM[code]}."
        incompatible = conflicts(code, completed, selected - {code})
        if incompatible:
            return f"{code} conflicts with " + ", ".join(sorted(incompatible)) + "."
        gaps = missing_groups(code, completed, selected - {code})
        if gaps:
            return f"{code} still requires " + " and ".join(" or ".join(g) for g in gaps) + "."
    return None

def requirement_options(major, covered):
    options = []
    for group in MAJORS[major]:
        options.append([
            frozenset(code for option in selected for code in option if code not in covered)
            for selected in combinations(group.options, group.choose)
        ])
    possible = {frozenset().union(*groups) for groups in product(*options)}
    return sorted(possible, key=lambda codes: (len(codes), credits(codes), tuple(sorted(codes))))

def requirement_lines(major, covered):
    result = []
    for group in MAJORS[major]:
        options = [" + ".join(option) for option in group.options]
        met = sum(set(option) <= covered for option in group.options)
        short = f"complete {group.choose} of {len(group.options)}" if len(options) > 1 else "required"
        result.append(f"{group.area} | {group.label} | {short} | {min(met, group.choose)}/{group.choose}")
        result.append("   " + " OR ".join(options) if group.choose == 1 else "   " + ", ".join(options))
    return result

@dataclass(frozen=True)
class Audit:
    completed_only_left: int
    left: int
    future_terms: int
    average: float | None
    rounded_average: int | None
    lines: tuple[str, ...]

    @property
    def warn(self):
        return (self.rounded_average or 0) >= 3

def audit_major(major, completed, in_progress=(), future_terms=4):
    if not 0 <= future_terms <= TOTAL_SEMESTERS:
        raise ValueError("Enter 0 to 8 future semesters.")
    done = normalized(completed)
    assumed = done | normalized(in_progress)
    completed_only_left = len(requirement_options(major, done)[0])
    left = len(requirement_options(major, assumed)[0])
    average = Fraction(left, future_terms) if future_terms else None
    rounded = int(average + Fraction(1, 2)) if average is not None else None
    return Audit(completed_only_left, left, future_terms, float(average) if average is not None else None,
                 rounded, tuple(requirement_lines(major, assumed)))

@dataclass(frozen=True)
class Recommendation:
    semesters: tuple[tuple[int, tuple[str, ...]], ...]
    unscheduled: tuple[str, ...]
    blocked: tuple[str, ...]

def _expand_prerequisites(missing, covered):
    targets = set(missing)
    blocked = set()
    changed = True
    while changed:
        changed = False
        for code in sorted(targets):
            if code in covered:
                continue
            if conflicts(code, covered):
                blocked.add(code)
            for group in missing_groups(code, covered, targets - {code}):
                if set(group) & (covered | targets):
                    continue
                viable = [other for other in group if not conflicts(other, covered)]
                if not viable:
                    blocked.add(code)
                    continue
                extra = min(viable, key=lambda other: (
                    len(missing_groups(other, covered)), COURSES[other].workload, other,
                ))
                targets.add(extra)
                changed = True
    return targets, blocked

def _schedule(targets, covered, from_term):
    selected = set(covered)
    pending = set(targets)
    schedule = []
    for term in range(from_term, TOTAL_SEMESTERS + 1):
        core = core_for_term(term, selected)
        current = [core] if core else []
        if core:
            pending.discard(core)
        major_pending = pending - set(COMMON_CORE.values())
        terms_left = TOTAL_SEMESTERS - term + 1
        current_target = (len(major_pending) + terms_left - 1) // terms_left
        dependents = {
            code: sum(
                any(code in group for group in PREREQUISITES.get(other, ()) + COREQUISITES.get(other, ()))
                for other in major_pending - {code}
            )
            for code in major_pending
        }
        ranked = sorted(major_pending, key=lambda code: (
            code != "COMPSCI 101", -dependents[code], COURSES[code].workload, code,
        ))
        added = 0
        progress = True
        while progress and added < current_target:
            progress = False
            for code in ranked:
                if code not in pending or added >= current_target:
                    continue
                if code == "COMPSCI 201" and "COMPSCI 101" in pending | set(current):
                    continue
                trial = (*current, code)
                if registration_problem(term, selected, trial):
                    continue
                current.append(code)
                pending.remove(code)
                progress = True
                added += 1
        schedule.append((term, tuple(current)))
        selected.update(current)
    return tuple(schedule), pending

def recommend(major, completed, in_progress=(), next_term=1):
    if not 1 <= next_term <= TOTAL_SEMESTERS + 1:
        raise ValueError("Next semester must be between 1 and 9.")
    covered = normalized(completed) | normalized(in_progress)
    core_left = set(COMMON_CORE.values()) - covered
    options = requirement_options(major, covered)
    best = None
    for missing in options:
        expanded, blocked = _expand_prerequisites(missing | core_left, covered)
        semesters, pending = _schedule(expanded, covered, next_term)
        from_plan = covered | {code for _, semester_codes in semesters for code in semester_codes}
        still_needed = set(requirement_options(major, from_plan)[0]) | (core_left & pending)
        loads = [difficulty(codes) for _, codes in semesters]
        spread = max(loads, default=0) - min(loads, default=0)
        peak_credits = max((credits(codes) for _, codes in semesters), default=0)
        above_target = max(0, peak_credits - TERM_CREDIT_TARGET)
        key = (len(still_needed), len(blocked & pending), len(pending), above_target, spread,
               len(expanded - missing - core_left), len(expanded), tuple(sorted(expanded)))
        if best is None or key < best[0]:
            best = (key, Recommendation(semesters, tuple(sorted(still_needed)), tuple(sorted(blocked & pending))))
    return best[1]
