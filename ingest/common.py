"""
Shared slug grammar, static maps, and path layout for the ingest pipeline.

Canonical file slug (used between data/, extract/ and resources/):
    {subject}--{nn}-{year}[-{variant}]     pyq            daa--05-2025-a.pdf
    {subject}--unit-{n}--{source}          notes          mlt--unit-1--akgec.pdf
    {subject}--question-bank               question_bank  daa--question-bank.pdf
    {subject}--syllabus                    syllabus       dbms--syllabus.pdf

Kind is the token right after `{subject}--`: digits -> pyq, "unit-" -> notes,
"question-bank" / "syllabus" -> fixed. Slugs use dashes only.

resources/ layout (filename = slug minus the subject prefix, dir carries code):
    AKTU/{year}/{code}/pyq/{year}-{idx}.md
    AKTU/{year}/{code}/notes/unit{n}/{source}.md
    AKTU/{year}/{code}/question_bank/question-bank.md
    AKTU/{year}/{code}/syllabus/syllabus.md

This module holds no DB access — only the two scripts that need the DB open it.
"""

import os
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(os.environ.get("BASE_DIR", Path(__file__).resolve().parents[1]))
DB_PATH = Path(os.environ.get("DB_PATH", BASE_DIR / "database.db"))
RESOURCES_ROOT = Path(os.environ.get("RESOURCES_ROOT", BASE_DIR / "resources"))
DATA_ROOT = Path(os.environ.get("DATA_ROOT", BASE_DIR / "data"))
EXTRACT_FROM = Path(os.environ.get("EXTRACT_FROM", BASE_DIR / "extract" / "from"))
EXTRACT_TO = Path(os.environ.get("EXTRACT_TO", BASE_DIR / "extract" / "to"))

# subject dir slug -> (db code, full name, year)
# Strictly scoped to aktu_btech_subject_codes.csv, deduplicating Sem 2/4/6 mirrors
# and cross-branch/cross-semester common subjects that share the same course;
# core H/IH suffixes in v0 map to non-H CSV codes for now.
SUBJECTS = {
    # Year 1 (Common CSE Stream)
    "physics":                 ("AAS101E",  "Quantum Physics and Applications",                      1),
    "chemistry":               ("AAS102D",  "Applied Chemistry for Smart Systems",                   1),
    "math-1":                  ("AAS103D",  "Calculus and Linear Algebra",                           1),
    "math-2":                  ("AAS203D",  "Numerical Methods",                                     1),
    "electrical":              ("AEE101A",  "Fundamentals of Electrical Engineering",                1),
    "electronics":             ("AEC101A",  "Fundamentals of Electronics Engineering",               1),
    "pps":                     ("ACS101",   "Programming Languages (PPS)",                           1),
    "iks":                     ("AAS104",   "Introduction to Indian Knowledge System",               1),
    "soft-skills":             ("AAS105",   "Professional Communication and Technical Writing",      1),
    "ai-prompt":               ("AAI101",   "Introduction to AI and Prompt Engineering",             1),
    "mechanical":              ("AME101A",  "Fundamentals of Mechanical Engineering",                1),
    "evs":                     ("AAC101",   "Environment and Sustainability",                        1),
    "essentials-of-ds":        ("ACS201",   "Essentials of Data Structure",                          1),
    "physics-lab":             ("AAS151",   "Applied Physics Lab",                                   1),
    "chemistry-lab":           ("AAS152D",  "Applied Chemistry for Smart Systems Lab",               1),
    "electrical-lab":          ("AEE151A",  "Electrical Engineering Lab",                            1),
    "electronics-lab":         ("AEC151A",  "Electronics Engineering Lab",                           1),
    "caed-lab":                ("ACE151E",  "Computer-Aided Engineering Drawing Lab",                1),
    "design-thinking-lab":     ("AID151",   "Innovation & Design Thinking Lab",                      1),
    "language-lab":            ("AAS153",   "Language Lab",                                          1),
    "gp-1":                    ("AGP151",   "General Proficiency (Sem 1)",                           1),
    "gp-2":                    ("AGP251",   "General Proficiency (Sem 2)",                           1),
    # Year 2 (CSE & Allied)
    "math-4":                  ("BAS303",   "Mathematics-IV",                                        2),
    "uhv":                     ("BVE301",   "Universal Human Value and Professional Ethics",         2),
    "technical-communication": ("BAS301",   "Technical Communication",                               2),
    "data-structure":          ("BCS301",   "Data Structure",                                        2),
    "coa":                     ("BCS302",   "Computer Organization and Architecture",                2),
    "dstl":                    ("BCS303",   "Discrete Structures and Theory of Logic",               2),
    "cyber-security":          ("BCC301",   "Cyber Security",                                        2),
    "python":                  ("BCC302",   "Python Programming",                                    2),
    "operating-system":        ("BCS401",   "Operating System",                                      2),
    "tafl":                    ("BCS402",   "Theory of Automata and Formal Languages",               2),
    "java-oops":               ("BCS403",   "Object Oriented Programming with Java",                 2),
    "data-structure-lab":      ("BCS351",   "Data Structure Lab",                                    2),
    "coa-lab":                 ("BCS352",   "Computer Organization and Architecture Lab",            2),
    "web-designing-workshop":  ("BCS353",   "Web Designing Workshop",                                2),
    "internship-y2":           ("BCC351",   "Internship Assessment / Mini Project (Sem 3)",          2),
    "operating-system-lab":    ("BCS451",   "Operating System Lab",                                  2),
    "java-oops-lab":           ("BCS452",   "Object Oriented Programming with Java Lab",             2),
    "cyber-security-workshop": ("BCS453",   "Cyber Security Workshop",                               2),
    "sports-yoga-2":           ("BVE451",   "Sports and Yoga-II",                                    2),
    "nss-2":                   ("BVE452",   "NSS-II",                                                2),
    # Year 3 (CSE, CSE-AI, CSE-AIML, IT)
    "dbms":                    ("BCS501H",  "Database Management System",                            3),
    "daa":                     ("BCS503H",  "Design and Analysis of Algorithm",                      3),
    "web-technology":          ("BCS502H",  "Web Technology",                                        3),
    "mlt":                     ("BCS055H",  "Machine Learning Techniques",                           3),
    "oosd":                    ("BCS054H",  "Object Oriented System Design with C++",                3),
    "constitution":            ("BNC501",   "Constitution of India / Indian Traditional Knowledge",  3),
    "ai":                      ("BCAI501",  "Artificial Intelligence",                               3),
    "data-analytics":          ("BCS052",   "Data Analytics",                                        3),
    "itcs":                    ("BNC502",   "Essence of Indian Traditional Knowledge",               3),
    "software-engineering":    ("BCS601",   "Software Engineering",                                  3),
    "compiler-design":         ("BCS602",   "Compiler Design",                                       3),
    "computer-networks":       ("BCS603",   "Computer Networks",                                     3),
    "big-data":                ("BCS061",   "Big Data",                                              3),
    "statistical-computing":   ("BCS051",   "Statistical Computing",                                 3),
    "computer-graphics":       ("BCS053",   "Computer Graphics",                                     3),
    "math-ai-ml":              ("BCAI051",  "Mathematical Foundation AI, ML and Data Science",       3),
    "dwdm":                    ("BCS058",   "Data Warehousing and Data Mining",                      3),
    "business-intelligence":   ("BCDS051",  "Business Intelligence and Analytics",                   3),
    "soft-computing":          ("BCS056",   "Application of Soft Computing",                         3),
    "image-processing":        ("BCS057",   "Image Processing",                                      3),
    "cloud-computing":         ("BCAM051",  "Cloud Computing",                                       3),
    "nlp":                     ("BCAI052",  "Natural Language Processing",                           3),
    "ar-vr":                   ("BCS062",   "Augmented and Virtual Reality",                         3),
    "blockchain":              ("BCS063",   "Blockchain Architecture Design",                        3),
    "data-compression":        ("BCS064",   "Data Compression",                                      3),
    "cyber-forensics":         ("BCAI061",  "Cyber Forensic Analytics",                              3),
    "image-analytics":         ("BCDS061",  "Image Analytics",                                       3),
    "social-media-analytics":  ("BCAM061",  "Social Media Analytics and Data Analysis",              3),
    "stream-processing":       ("BCAM062",  "Stream Processing and Analytics",                       3),
    "dbms-lab":                ("BCS551H",  "Database Management Systems Lab",                       3),
    "web-technology-lab":      ("BCS552H",  "Web Technology Lab",                                    3),
    "daa-lab":                 ("BCS553H",  "Design and Analysis of Algorithm Lab",                  3),
    "ai-lab":                  ("BCAI551",  "Artificial Intelligence Lab",                           3),
    "mini-project-y3":         ("BCS554",   "Mini Project / Internship Assessment (Sem 5)",          3),
    "data-analytics-lab":      ("BADS651",  "Data Analytics Lab",                                    3),
    "software-engineering-lab": ("BCS651",  "Software Engineering Lab",                              3),
    "compiler-design-lab":     ("BCS652",   "Compiler Design Lab",                                   3),
    "computer-networks-lab":   ("BCS653",   "Computer Networks Lab",                                 3),
    # Year 4 (CSE, CSE-AI, CSE-AIML, IT)
    "ai-4th":                  ("BCS701",   "Artificial Intelligence (7th Sem)",                     4),
    "deep-learning":           ("BAI701",   "Deep Learning",                                         4),
    "cryptography":            ("BCS072",   "Cryptography and Network Security",                     4),
    "generative-ai":           ("BAI070",   "Principles of Generative AI",                           4),
    "iot":                     ("BCS070",   "Internet of Things",                                    4),
    "dda":                     ("BCS073",   "Design & Development of Applications",                  4),
    "mini-project-y4":         ("BCS752",   "Mini Project / Internship Assessment (Sem 7)",          4),
    "project-1":               ("BCS753",   "Project-I",                                             4),
    "startup-assessment":      ("BCS754",   "Startup and Entrepreneurial Activity Assessment",       4),
    "project-2":               ("BCS851",   "Project-II",                                            4),
}

# source slug in filenames -> name stored in the sources table
SOURCES = {
    "gateway":      "Gateway Classes",
    "akgec":        "AKGEC",
    "coreconcepts": "Core Concepts",
    "aktu":         "AKTU",
    "edushine":     "Edushine",
    "multiatoms":   "Multi Atoms",
    "krazykaksha":  "Krazy Kaksha",
    "eiov":         "EIOV",
    "itechworld":   "I Tech World",
    "rrsimt":       "RRSIMT",
    "handwritten":  "Handwritten",
    "notesgallery": "NotesGallery",
    "digital":      "Digital Notes",
    "brevis":       "Brevi Learning",
    "lakshya":      "Lakshya Academy",
    "institute":    "Institute Notes",
    "quantum":      "Quantum Series",
    "aktunotes":    "AKTU Notes",
    "ycotes":       "YCotes",
}

AKTU = "AKTU"  # source used by pyq / syllabus

# source recorded in the DB for kinds whose slug carries no source
DEFAULT_SOURCE_BY_KIND = {
    "pyq": AKTU,
    "question_bank": "Gateway Classes",
    "syllabus": AKTU,
}

RESOURCE_TYPES = ("syllabus", "notes", "pyq", "question_bank")

RE_PDF_STEM = re.compile(r"^(\d{2})-(\d{4})(?:-([a-z0-9]+))?$")
RE_UNIT_SOURCE = re.compile(r"^unit-(\d+)--([a-z0-9]+)$")


@dataclass
class Resource:
    """A parsed canonical slug."""

    subject: str    # key into SUBJECTS
    kind: str       # 'pyq' | 'notes' | 'question_bank' | 'syllabus'
    nn: int | None = None
    year: str | None = None
    variant: str = ""
    unit: int | None = None
    source: str | None = None   # source slug; None for source-less kinds

    @property
    def code(self) -> str:
        return SUBJECTS[self.subject][0]

    def label(self) -> str:
        """DB label; for pyq the caller supplies the index-derived label."""
        if self.kind == "notes":
            return f"Unit {self.unit}"
        return ""

    def source_name(self) -> str:
        if self.kind == "notes":
            if self.source in SOURCES:
                return SOURCES[self.source]
            if len(self.source) > 4 and self.source[:-4] in SOURCES:
                return f"{SOURCES[self.source[:-4]]} ({self.source[-4:]})"
            return self.source.capitalize()
        return DEFAULT_SOURCE_BY_KIND[self.kind]

    def slug(self) -> str:
        """Canonical file stem (without extension)."""
        if self.kind == "pyq":
            base = f"{self.nn:02d}-{self.year}"
            return f"{self.subject}--{base}-{self.variant}" if self.variant else f"{self.subject}--{base}"
        if self.kind == "notes":
            return f"{self.subject}--unit-{self.unit}--{self.source}"
        if self.kind == "question_bank":
            return f"{self.subject}--question-bank"
        return f"{self.subject}--syllabus"

    def rel_path(self, pyq_label: str | None = None) -> str:
        """Path under RESOURCES_ROOT, forward slashes."""
        y = SUBJECTS[self.subject][2]
        if self.kind == "pyq":
            assert pyq_label is not None, "pyq needs an index-derived label"
            return f"AKTU/{y}/{self.code}/pyq/{pyq_label}.md"
        if self.kind == "notes":
            return f"AKTU/{y}/{self.code}/notes/unit{self.unit}/{self.source}.md"
        if self.kind == "question_bank":
            return f"AKTU/{y}/{self.code}/question_bank/question-bank.md"
        return f"AKTU/{y}/{self.code}/syllabus/syllabus.md"


def parse_slug(stem: str) -> Resource | None:
    """Parse a canonical slug; returns None if it doesn't match the grammar."""
    subject, sep, rest = stem.partition("--")
    if not sep or subject not in SUBJECTS:
        return None
    m = RE_UNIT_SOURCE.match(rest)
    if m:
        return Resource(subject, "notes", unit=int(m.group(1)), source=m.group(2))
    if rest == "question-bank":
        return Resource(subject, "question_bank")
    if rest == "syllabus":
        return Resource(subject, "syllabus")
    m = RE_PDF_STEM.match(rest)
    if m:
        return Resource(subject, "pyq", nn=int(m.group(1)), year=m.group(2), variant=m.group(3) or "")
    return None


def pyq_index_map() -> dict[tuple[str, str, int, str], int]:
    """
    (subject, year, nn, variant) -> 0-based idx within (subject, year).

    Built from the full set of PYQ PDFs in data/, sorted by (nn, variant).
    Deterministic and DB-free, so 01 and 02 always derive the same label.
    """
    groups: dict[tuple[str, str], list[tuple[int, str]]] = defaultdict(list)
    for subject, (_, _, yr) in SUBJECTS.items():
        for pdf in (DATA_ROOT / f"year-{yr}" / subject / "pyqs").glob("*.pdf"):
            m = RE_PDF_STEM.match(pdf.stem)
            if m:
                groups[(subject, m.group(2))].append((int(m.group(1)), m.group(3) or ""))
    out: dict[tuple[str, str, int, str], int] = {}
    for (subject, year), items in groups.items():
        items.sort()
        for idx, (nn, variant) in enumerate(items):
            out[(subject, year, nn, variant)] = idx
    return out
