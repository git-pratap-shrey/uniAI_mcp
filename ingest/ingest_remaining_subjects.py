"""
Ingest notes for DAA, Web Technology, MLT, OOSD, and Constitution.

Sources (extract/to/) use the naming convention:
  {subject}--unit-{n}--{source}.md   → notes
  {subject}--Question-Bank.md        → skipped (not a resource type in the DB)

PYQs for these subjects are still raw PDFs in data/year-3/{subject}/pyqs/
and have not been OCR-extracted yet, so they are NOT ingested here.

Constitution (BNC501) is a new subject — it gets inserted into the DB.
"""

import os
import re
import shutil
import sqlite3
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

DB_PATH = Path(os.environ["DB_PATH"])
RESOURCES_ROOT = Path(os.environ["RESOURCES_ROOT"])
EXTRACT_DIR = Path("/home/anon/PROJECTS/uniAI-MCP/extract/to")

# Maps subject folder prefix → (db_code, full_name, year)
# Constitution is new and must be inserted into subjects.
SUBJECTS = {
    "daa":            ("BCS503H",  "Design and Analysis of Algorithm",                     3),
    "web-technology": ("BCS502IH", "Web Technology",                                       3),
    "mlt":            ("BCS055H",  "Machine Learning Techniques",                          3),
    "oosd":           ("BCS054H",  "Object Oriented System Design with C++",               3),
    "constitution":   ("BNC501",   "Constitution of India / Indian Traditional Knowledge", 3),
}

# Source name normalisation: file stem → (DB source name, dest filename stem)
# dest filename stem is what gets written to disk (e.g. "gateway-classes" → "gateway-classes.md")
SOURCE_NAME_MAP = {
    "gateway":      ("Gateway Classes", "gateway-classes"),
    "akgec":        ("AKGEC",           "akgec"),
    "coreconcepts": ("Core Concepts",   "coreconcepts"),
    "aktu":         ("AKTU",            "aktu"),
    "edushine":     ("Edushine",        "edushine"),
}


def get_or_create_source(cursor: sqlite3.Cursor, name: str) -> int:
    cursor.execute("INSERT OR IGNORE INTO sources (name) VALUES (?)", (name,))
    cursor.execute("SELECT id FROM sources WHERE name = ?", (name,))
    return cursor.fetchone()[0]


def get_or_create_subject(
    cursor: sqlite3.Cursor, code: str, name: str, year: int
) -> int:
    cursor.execute(
        "INSERT OR IGNORE INTO subjects (year, name, code) VALUES (?, ?, ?)",
        (year, name, code),
    )
    cursor.execute("SELECT id FROM subjects WHERE code = ?", (code,))
    return cursor.fetchone()[0]


def ingest_notes(
    cursor: sqlite3.Cursor,
    subject_key: str,
    code: str,
    subject_id: int,
    dry_run: bool,
) -> None:
    """
    Find all  {subject_key}--unit-{n}--{source}.md  files in EXTRACT_DIR,
    copy them to resources/AKTU/3/{code}/notes/unit{n}/{source}.md,
    and upsert a DB record.
    """
    pattern = re.compile(
        rf"^{re.escape(subject_key)}--unit-(\d+)--([a-z0-9]+)\.md$"
    )

    found = 0
    for src_file in sorted(EXTRACT_DIR.glob(f"{subject_key}--unit-*.md")):
        m = pattern.match(src_file.name)
        if not m:
            print(f"  SKIP (no match): {src_file.name}")
            continue

        unit_num = int(m.group(1))
        raw_source = m.group(2)
        source_entry = SOURCE_NAME_MAP.get(raw_source)
        if source_entry:
            source_name, dest_stem = source_entry
        else:
            source_name = raw_source.capitalize()
            dest_stem = raw_source

        dest_dir = RESOURCES_ROOT / "AKTU" / "3" / code / "notes" / f"unit{unit_num}"
        dest_file = dest_dir / f"{dest_stem}.md"
        rel_path = str(Path("AKTU") / "3" / code / "notes" / f"unit{unit_num}" / f"{dest_stem}.md")

        print(f"  NOTES unit{unit_num} [{source_name}]: {src_file.name} → {rel_path}")

        if not dry_run:
            dest_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_file, dest_file)

            source_id = get_or_create_source(cursor, source_name)
            cursor.execute(
                """
                INSERT OR IGNORE INTO resources
                    (subject_id, resource_type, source_id, label, file_path)
                VALUES (?, 'notes', ?, ?, ?)
                """,
                (subject_id, source_id, f"Unit {unit_num}", rel_path),
            )
            if cursor.rowcount == 0:
                print(f"    (already in DB, skipped insert)")

        found += 1

    if found == 0:
        print(f"  WARNING: no notes files found for subject '{subject_key}'")


def main(dry_run: bool = False) -> None:
    if dry_run:
        print("=" * 60)
        print("DRY RUN — no files will be copied, no DB changes made")
        print("=" * 60)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    for subject_key, (code, name, year) in SUBJECTS.items():
        print(f"\n{'='*60}")
        print(f"Subject: {name} ({code})  [key: {subject_key}]")
        print(f"{'='*60}")

        if dry_run:
            subject_id = -1  # placeholder
            print(f"  Would ensure subject exists: code={code}, name={name}, year={year}")
        else:
            subject_id = get_or_create_subject(cursor, code, name, year)
            print(f"  subject_id={subject_id}")

        ingest_notes(cursor, subject_key, code, subject_id, dry_run)

    if not dry_run:
        conn.commit()
        print("\nAll changes committed.")
    else:
        print("\nDry run complete — no changes made.")

    conn.close()


if __name__ == "__main__":
    import sys
    dry = "--dry-run" in sys.argv
    main(dry_run=dry)
