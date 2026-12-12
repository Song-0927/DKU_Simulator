"""The simulation model. No Tkinter code lives here."""

from dataclasses import dataclass, field

from .catalog import COMMON_CORE, COURSES, DECLARE_AT_SESSION, MAJORS, TOTAL_SEMESTERS, canonical
from .planner import credits, registration_problem

ACTIVITY_LABELS = {
    "study": "Study", "research": "Research", "leadership": "Leadership",
    "social": "Social", "rest": "Recovery (rest + exercise)",
}
ATTRIBUTE_NAMES = ("knowledge", "experience", "fitness", "relationship")
MILESTONES = {
    "study": (48, "Dedicated Scholar"),
    "research": (40, "Emerging Researcher"),
    "leadership": (32, "Campus Organizer"),
    "rest": (40, "Power Bank"),
}

def clamp(score):
    return max(0, min(100, round(score, 1)))

def attribute_change(actual, target, strength):
    return strength * (actual - target)

@dataclass
class Student:
    follow_through_rate: float = 0.75
    exercise_percent: int = 40
    knowledge: float = 50
    experience: float = 50
    fitness: float = 50
    relationship: float = 50
    total_effective_study: float = 0
    project_progress: float = 0
    activity_totals: dict = field(default_factory=dict)
    milestones: dict = field(default_factory=dict)

    strongest_subject: str = ""
    favorite_subject: str = ""

    def personal_workload(self, codes):
        total = 0
        for code in codes:
            subject = code.split()[0]
            factor = 1
            if subject == self.strongest_subject:
                factor = 0.85
            elif subject == self.favorite_subject:
                factor = 0.95
            total += COURSES[code].workload * factor
        return total

    def __post_init__(self):
        if not 0 <= self.follow_through_rate <= 1:
            raise ValueError("Follow-through rate must be between 0% and 100%.")
        if type(self.exercise_percent) is not int or not 0 <= self.exercise_percent <= 100:
            raise ValueError("Exercise percentage must be a whole number from 0 to 100.")

    def effective_study(self, planned):
        knowledge_multiplier = 0.85 + self.knowledge * 0.003
        return planned * self.follow_through_rate * knowledge_multiplier

    def reflect(self, amount):
        self.follow_through_rate = max(0, min(1, round(self.follow_through_rate + amount, 2)))

    def apply_session(self, allocation, effective, exercise, study_target, session):
        rest = allocation.get("rest", 0) - exercise
        research = allocation.get("research", 0)
        leadership = allocation.get("leadership", 0)
        social = allocation.get("social", 0)
        self.total_effective_study += effective
        self.project_progress += research * (0.75 + self.experience / 100)

        self.knowledge = clamp(self.knowledge + attribute_change(effective, study_target, 2.5))
        self.experience = clamp(self.experience + attribute_change(research + leadership, 1, 2))
        self.fitness = clamp(self.fitness + attribute_change(exercise, 0.6, 4))
        self.relationship = clamp(self.relationship + attribute_change(social + leadership * 0.25, 1, 3))

        messages = []
        recorded = dict(allocation, rest=rest, exercise=exercise)
        for name, time in recorded.items():
            self.activity_totals[name] = self.activity_totals.get(name, 0) + time
        for activity, (target, title) in MILESTONES.items():
            if self.activity_totals.get(activity, 0) >= target and title not in self.milestones:
                self.milestones[title] = session
                messages.append(f"Milestone earned: {title}")
        for title, achieved in (
            ("Research portfolio", self.project_progress >= 20),
            ("Peer support network", self.relationship >= 75),
        ):
            if achieved and title not in self.milestones:
                self.milestones[title] = session
                messages.append(f"Milestone earned: {title}")
        return tuple(messages)

@dataclass(frozen=True)
class SessionResult:
    session: int
    effective_study: float
    study_target: float
    exercise: float
    rest: float
    changes: dict
    passed: tuple[str, ...]
    failed: tuple[str, ...]
    messages: tuple[str, ...]

@dataclass
class Game:
    student: Student
    session: int = 1
    base_budget: int = 10
    major: str | None = None
    completed: set[str] = field(default_factory=set)
    semester_courses: dict[int, tuple[str, ...]] = field(default_factory=dict)
    study_by_semester: dict[int, list[tuple[float, float]]] = field(default_factory=dict)

    exchange_semester: int | None = None
    project_outcome: str = ""
    project_grade_cap: bool = False
    exchange_totals: dict = field(default_factory=dict)

    @property
    def semester(self):
        return (self.session + 1) // 2

    @property
    def finished(self):
        return self.session > TOTAL_SEMESTERS * 2

    @property
    def needs_major(self):
        return not self.finished and self.session >= DECLARE_AT_SESSION and self.major is None

    @property
    def time_budget(self):
        if self.semester == self.exchange_semester:
            return 15
        return self.base_budget - int(self.student.fitness < 30)

    @property
    def research_available(self):
        return self.session >= 3 and (
            self.student.activity_totals.get("study", 0) > 10 or self.student.experience >= 60
        )

    @property
    def activities(self):
        return tuple(name for name in ACTIVITY_LABELS if name != "research" or self.research_available)

    @property
    def current_courses(self):
        return self.semester_courses.get(self.semester, ())

    @property
    def tracked_credits(self):
        return credits(self.completed)

    def declare_major(self, major):
        if not self.needs_major:
            raise ValueError("In this game, declaration takes place at the start of session 8.")
        if major not in MAJORS:
            raise ValueError("Choose a major track from the planner.")
        self.major = major

    def register(self, courses):
        if self.finished or self.session % 2 == 0 or self.semester in self.semester_courses:
            raise ValueError("Courses are chosen once at the start of each semester.")
        codes = tuple(map(canonical, courses))
        if not codes:
            raise ValueError("Choose at least one course.")
        error = registration_problem(self.semester, self.completed, codes)
        if error:
            raise ValueError(error)
        self.semester_courses[self.semester] = codes

    def term_study_target(self):
        codes = self.current_courses
        has_common_core = any(code in COMMON_CORE.values() for code in codes)
        support = self.student.relationship * 0.004 if has_common_core else 0
        return max(1.5, 1.4 + 0.23 * self.student.personal_workload(codes) - support)

    def advance_session(self, allocation):
        if self.finished or not self.current_courses or self.needs_major:
            raise ValueError("Complete registration and any required major declaration first.")
        if set(allocation) - set(self.activities):
            raise ValueError("An activity in this allocation is unavailable.")
        if any(type(time) is not int or time < 0 for time in allocation.values()):
            raise ValueError("Enter a non-negative whole number for each activity.")
        if sum(allocation.values()) != self.time_budget:
            raise ValueError(f"Allocate exactly {self.time_budget} time units.")

        student = self.student
        session = self.session
        term = self.semester
        courses = self.current_courses
        initial = {name: getattr(student, name) for name in ATTRIBUTE_NAMES}
        research_before = self.research_available
        study_target = self.term_study_target()
        effective = student.effective_study(allocation.get("study", 0))
        exercise = allocation.get("rest", 0) * student.exercise_percent / 100
        rest = allocation.get("rest", 0) - exercise
        messages = list(student.apply_session(allocation, effective, exercise, study_target, session))

        if term == self.exchange_semester:
            for key, units in allocation.items():
                self.exchange_totals[key] = self.exchange_totals.get(key, 0) + units

        assessments = self.study_by_semester.setdefault(term, [])
        assessments.append((effective, study_target))
        passed = []
        failed = []
        if session % 2 == 0:
            mean = sum(earned for earned, _ in assessments) / len(assessments)
            mean_target = sum(target for _, target in assessments) / len(assessments)
            for code in courses:
                target = max(1.0, mean_target + 0.22 * (COURSES[code].difficulty - 2))
                outcome = passed if mean >= target else failed
                outcome.append(code)
            self.completed.update(passed)
            if "INFOSCI 102" in passed and self.project_grade_cap:
                messages.append("INFOSCI 102 | Simulated grade: B")
        self.session += 1
        if not self.finished and not research_before and self.research_available:
            messages.append("Research unlocked for next session.")
        changes = {name: round(getattr(student, name) - before, 1) for name, before in initial.items()}
        return SessionResult(session, effective, study_target, exercise, rest, changes,
                             tuple(passed), tuple(failed), tuple(messages))
