"""
Recovers from the partially-failed PYQ reassignment.

Strategy:
1. Delete all 80 PYQ records from the DB (they all still point to BCS501H paths)
2. Build the complete label→subject mapping from the PDF filenames
3. For each (label, subject) pair, locate the file on disk (it may already be
   in the right place from the partial run, or still in BCS501H/pyq/)
4. Move it to the final destination if not already there
5. Reinsert DB records with correct subject_id, label, file_path

No dry_run mode — this is a targeted recovery, run after inspecting the output.
"""

import re
import shutil
import sqlite3
from collections import defaultdict
from pathlib import Path

from dotenv import load_dotenv
import os

load_dotenv()

DB_PATH = Path(os.environ["DB_PATH"])
RESOURCES_ROOT = Path(os.environ["RESOURCES_ROOT"])
DATA_ROOT = Path("/home/anon/PROJECTS/uniAI-MCP/data/year-3")

SUBJECT_DIR_TO_CODE = {
    "dbms":           "BCS501H",
    "daa":            "BCS503H",
    "web-technology": "BCS502IH",
    "mlt":            "BCS055H",
    "oosd":           "BCS054H",
    "constitution":   "BNC501",
}


def extract_year(stem: str) -> str | None:
    m = re.search(r'-(\d{4})(?:-\w+)?$', stem)
    return m.group(1) if m else None


def build_full_plan() -> list[tuple]:
    """
    Returns list of (orig_label, subject_key, code, final_rel_path)
    with final per-subject-per-year 0-based indexing.
    """
    all_stems: list[str] = []
    for subj_dir in SUBJECT_DIR_TO_CODE:
        pyqs_dir = DATA_ROOT / subj_dir / "pyqs"
        if not pyqs_dir.exists():
            continue
        for pdf in pyqs_dir.glob("*.pdf"):
            all_stems.append(f"{subj_dir}--{pdf.stem}")

    # Group by year, sort within year → assigns orig labels
    year_groups: dict[str, list[str]] = defaultdict(list)
    for stem in all_stems:
        year = extract_year(stem)
        if year:
            year_groups[year].append(stem)

    orig_label_to_subj: dict[str, str] = {}
    for year, stems in year_groups.items():
        for idx, stem in enumerate(sorted(stems)):
            subj_key = stem.split("--")[0]
            orig_label_to_subj[f"{year}-{idx}"] = subj_key

    # Group by (code, year) and re-index
    code_year_entries: dict[tuple, list[tuple]] = defaultdict(list)
    for orig_label, subj_key in orig_label_to_subj.items():
        code = SUBJECT_DIR_TO_CODE[subj_key]
        year = orig_label.split("-")[0]
        orig_idx = int(orig_label.split("-")[1])
        code_year_entries[(code, year)].append((orig_idx, orig_label, subj_key))

    plan = []
    for (code, year), entries in code_year_entries.items():
        entries.sort(key=lambda e: e[0])
        for new_idx, (_, orig_label, subj_key) in enumerate(entries):
            final_rel = f"AKTU/3/{code}/pyq/{year}-{new_idx}.md"
            plan.append((orig_label, subj_key, code, final_rel))

    return plan


def find_file_on_disk(orig_label: str) -> Path | None:
    """
    Look for the file by scanning all subject pyq directories.
    The file could be at its final destination already, or still in BCS501H/pyq
    under its original label name.
    """
    # Scan all pyq dirs
    for path in RESOURCES_ROOT.glob("AKTU/3/*/pyq/*.md"):
        if path.stem == orig_label:
            return path
    return None


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Get AKTU source id
    cursor.execute("SELECT id FROM sources WHERE name = 'AKTU'")
    aktu_source_id = cursor.fetchone()[0]

    # Step 1: Delete all PYQ records (they're all wrong / stale)
    cursor.execute("""
        DELETE FROM resources
        WHERE resource_type = 'pyq'
    """)
    deleted = cursor.rowcount
    print(f"Deleted {deleted} stale PYQ records from DB.")
    conn.commit()

    # Step 2: Build full plan
    plan = build_full_plan()
    print(f"Plan: {len(plan)} PYQ entries across all subjects.")

    # Step 3: Locate, move, and reinsert
    errors = []
    inserted = 0
    skipped_already_correct = 0

    # Collect all files currently on disk indexed by stem for fast lookup
    all_pyq_on_disk: dict[str, Path] = {}
    for path in RESOURCES_ROOT.glob("AKTU/3/*/pyq/*.md"):
        all_pyq_on_disk[path.stem] = path

    for orig_label, subj_key, code, final_rel in plan:
        final_abs = RESOURCES_ROOT / final_rel
        final_label = final_abs.stem  # e.g. "2026-0"

        # Find the file — it could be anywhere
        current_path = all_pyq_on_disk.get(orig_label)
        if current_path is None:
            # Maybe already moved to final destination with new label
            current_path = all_pyq_on_disk.get(final_label) if final_label != orig_label else None
            if current_path is None or str(current_path) != str(final_abs):
                # Still can't find it
                if final_abs.exists():
                    current_path = final_abs
                else:
                    errors.append(f"FILE NOT FOUND: orig_label={orig_label}, expected at {final_rel}")
                    continue

        # Move if not already at destination
        if current_path != final_abs:
            final_abs.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(current_path), str(final_abs))
            # Update our in-memory index
            all_pyq_on_disk.pop(current_path.stem, None)
            all_pyq_on_disk[final_label] = final_abs
        else:
            skipped_already_correct += 1

        # Get subject_id
        cursor.execute("SELECT id FROM subjects WHERE code = ?", (code,))
        row = cursor.fetchone()
        if not row:
            errors.append(f"Subject not in DB: {code}")
            continue
        subject_id = row[0]

        cursor.execute("""
            INSERT OR REPLACE INTO resources
                (subject_id, resource_type, source_id, label, file_path)
            VALUES (?, 'pyq', ?, ?, ?)
        """, (subject_id, aktu_source_id, final_label, final_rel))
        inserted += 1

    conn.commit()
    conn.close()

    print(f"\nResults:")
    print(f"  Inserted: {inserted} records")
    print(f"  Already at destination (no move needed): {skipped_already_correct}")
    if errors:
        print(f"\n⚠ ERRORS ({len(errors)}):")
        for e in errors:
            print(f"  {e}")
    else:
        print(f"\n✓ No errors. All PYQs correctly assigned.")

    # Verify
    print("\n--- Final DB summary ---")
    conn2 = sqlite3.connect(DB_PATH)
    cur2 = conn2.cursor()
    cur2.execute("""
        SELECT s.code, COUNT(*) cnt
        FROM resources r JOIN subjects s ON r.subject_id = s.id
        WHERE r.resource_type = 'pyq'
        GROUP BY s.code ORDER BY s.code
    """)
    for row in cur2.fetchall():
        print(f"  {row[0]}: {row[1]} PYQs")
    conn2.close()


if __name__ == "__main__":
    main()
