"""Bulletin index and the requirement rules transcribed for this prototype."""

from dataclasses import dataclass
import json
from pathlib import Path
import re

BULLETIN_YEAR = "2026-2027"
COMMON_CORE = {2: "CCORE 101", 4: "CCORE 201", 6: "CCORE 202"}
DECLARE_AT_SESSION = 8
TOTAL_SEMESTERS = 8
TERM_CREDIT_TARGET = 16
TERM_CREDIT_LIMIT = 18
DUKE_DEGREE_CREDIT_REFERENCE = 136
DEGREE_CHECKLIST = (
    "Distribution and quantitative reasoning",
    "Language track and writing",
    "Signature Work, including the product",
    "Mini-term and DKU 101",
    "Duke-taught credits and cohort-specific requirements",
)

@dataclass(frozen=True)
class Course:
    code: str
    title: str
    credits: float
    listed_credits: str
    difficulty: int

    @property
    def workload(self):
        return self.difficulty * self.credits / 4

    @property
    def label(self):
        return f"{self.code} | {self.title}"

@dataclass(frozen=True)
class Requirement:
    area: str
    label: str
    choose: int
    options: tuple[tuple[str, ...], ...]

def required(area, *codes):
    return tuple(Requirement(area, code, 1, ((code,),)) for code in codes)

def choice(area, label, choose, *options):
    return Requirement(area, label, choose, tuple((code,) for code in options))

def code_key(code):
    return re.sub(r"^([A-Z&]+)\s*(?=\d)", r"\1 ", code.strip().upper())

COURSES = {}
ALIASES = {}
PREFERRED_CODES = {
    "COMPSCI 309": "STATS 302",
    "MEDIA 104": "INFOSCI 104",
}
with Path(__file__).with_name("catalog_index.json").open(encoding="utf-8") as file:
    for equivalent_codes, title, credits in json.load(file):
        code = next((PREFERRED_CODES[c] for c in equivalent_codes if c in PREFERRED_CODES), equivalent_codes[0])
        number = int(re.search(r"\d+", code).group())
        high_credit = float(re.split(r"[-–]", credits)[-1])
        difficulty = 4 if code in COMMON_CORE.values() or number >= 300 else 2
        if difficulty == 2 and number >= 200:
            difficulty = 3
        COURSES[code] = Course(code, title, high_credit, credits, difficulty)
        ALIASES.update({alias: code for alias in equivalent_codes})

def canonical(code):
    key = code_key(code)
    return ALIASES.get(key, key)

FOUNDATION = "Foundation"
INTER = "Interdisciplinary"
DISC = "Disciplinary"
CALCULUS = Requirement(FOUNDATION, "Calculus", 1, (("MATH 105",), ("MATH 101A", "MATH 101B")))
SCIENCE = ("BIOL 110", "CHEM 110", "PHYS 121", "INTGSCI 205")
AMCS_FOUNDATION = (CALCULUS, choice(FOUNDATION, "Integrated science", 2, *SCIENCE))
AMCS_MATH = required(INTER, "MATH 201", "MATH 202", "MATH 206", "MATH 302")
INTRO = ("COMPSCI 101", "STATS 102")
CS_DISCIPLINARY = (
    *required(DISC, "COMPSCI 201", "COMPSCI 203", "COMPSCI 205", "COMPSCI 308"),
    choice(DISC, "CS disciplinary elective", 1, "COMPSCI 306", "COMPSCI 310", "COMPSCI 311"),
)

MAJORS = {
    "Applied Mathematics and Computational Sciences / Computer Science": (
        *AMCS_FOUNDATION,
        *AMCS_MATH,
        choice(INTER, "Introductory computing or data science", 1, *INTRO),
        *CS_DISCIPLINARY,
    ),
    "Applied Mathematics and Computational Sciences / Mathematics": (
        *AMCS_FOUNDATION,
        *AMCS_MATH,
        choice(INTER, "Introductory computing", 1, *INTRO, "COMPSCI 201"),
        *required(DISC, "MATH 203", "MATH 303", "MATH 307", "MATH 308"),
        choice(DISC, "Algebra or topology", 1, "MATH 401", "MATH 409"),
        choice(DISC, "Applied mathematics", 1, "MATH 403", "MATH 405", "MATH 406"),
    ),
    "Computation and Design / Computer Science": (
        *required(FOUNDATION, "MATH 206"),
        CALCULUS,
        choice(FOUNDATION, "Lab science", 1, *SCIENCE[:3]),
        choice(INTER, "Introductory computing or data science", 1, *INTRO),
        *required(INTER, "INFOSCI 102", "INFOSCI 103", "INFOSCI 104", "STATS 202", "COMPDSGN 490"),
        *CS_DISCIPLINARY,
    ),
    "Data Science": (
        *AMCS_FOUNDATION,
        *required(INTER, "COMPSCI 201", "STATS 302", "STATS 303", "STATS 401", "STATS 402"),
        *required(DISC, "MATH 201", "MATH 202", "MATH 206", "STATS 211", "COMPSCI 301", "MATH 304", "MATH 305"),
    ),
}

# Each inner group is a list of alternatives. Every group needs one member.
CALCULUS_PREREQ = ("MATH 101B", "MATH 105")
ML_PREREQ = (("MATH 201",), ("MATH 202",), ("MATH 206",), ("COMPSCI 201",))
PREREQUISITES = {
    "CCORE 201": (("CCORE 101",),),
    "CCORE 202": (("CCORE 201",),),
    "MATH 101B": (("MATH 101A",),),
    "PHYS 121": (CALCULUS_PREREQ,),
    "INTGSCI 205": (SCIENCE[:3],),
    "MATH 201": (CALCULUS_PREREQ,),
    "MATH 202": (CALCULUS_PREREQ,),
    "MATH 203": (CALCULUS_PREREQ,),
    "MATH 206": (CALCULUS_PREREQ,),
    "MATH 302": (("MATH 201",), ("MATH 202",), ("COMPSCI 101", "COMPSCI 201", "STATS 102")),
    "MATH 303": (("MATH 201",), ("MATH 202",)),
    "MATH 304": (("MATH 201",), ("MATH 202",), ("STATS 211",), ("COMPSCI 101", "COMPSCI 201", "STATS 102")),
    "MATH 305": (("MATH 201",), ("MATH 202",)),
    "MATH 307": (("MATH 201",), ("MATH 202",), ("MATH 203",)),
    "MATH 308": (("MATH 203", "STATS 211"),),
    "MATH 403": (("MATH 303",), ("MATH 308",)),
    "MATH 405": ML_PREREQ[:3],
    "MATH 406": (("MATH 201",), ("MATH 202",)),
    "MATH 409": (("MATH 308",),),
    "COMPSCI 205": (("COMPSCI 201",),),
    "COMPSCI 301": (("COMPSCI 201",),),
    "COMPSCI 306": (("COMPSCI 201",),),
    "COMPSCI 308": (("COMPSCI 201",), ("COMPSCI 203", "MATH 206")),
    "COMPSCI 310": (("COMPSCI 201",),),
    "COMPSCI 311": (("COMPSCI 205",),),
    "INFOSCI 102": (INTRO,),
    "STATS 202": (("STATS 101", "MATH 206"),),
    "STATS 211": (("MATH 206",),),
    "STATS 302": ML_PREREQ,
    "STATS 303": (("STATS 302", "MATH 405"), ("COMPSCI 201",)),
    "STATS 401": (("MATH 206",), ("COMPSCI 201",)),
    "STATS 402": (("STATS 302", "MATH 405"), ("COMPSCI 201",)),
    "CAPSTONE 496": (("CAPSTONE 495",),),
}
COREQUISITES = {
    "COMPSCI 203": (("COMPSCI 201", "MATH 202"),),
    "COMPSCI 306": (("COMPSCI 205",),),
    "STATS 303": (("STATS 211",), ("MATH 305",)),
}
ANTI_REQUISITES = {
    "COMPSCI 101": frozenset(("COMPSCI 201", "STATS 102")),
    "STATS 102": frozenset(("COMPSCI 101",)),
    "MATH 105": frozenset(("MATH 101A", "MATH 101B")),
    "MATH 101A": frozenset(("MATH 105",)),
    "MATH 101B": frozenset(("MATH 105",)),
    "MATH 405": frozenset(("STATS 302",)),
    "STATS 202": frozenset(("STATS 302", "MATH 405")),
}
EARLIEST_TERM = {
    **{course: term for term, course in COMMON_CORE.items()},
    "CAPSTONE 495": 7,
    "CAPSTONE 496": 7,
    "COMPDSGN 490": 7,
}
SIMULATION_COURSES = COURSES.keys()
