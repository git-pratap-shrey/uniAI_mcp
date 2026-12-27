# Run command: uv run python ingest/01_sync_pdfs.py [--dry-run] [-v]
"""
Stage raw PDFs from data/ into extract/from/ so they can be OCR'd
(extract_ollama.py reads extract/from/ and writes extract/to/).

For every PDF under data/year-3/{subject}/, build the canonical slug
(see common.py), derive the resource it would become, then:

    - skip if the DB already has that resource row          ("old")
    - skip if the published file already exists in resources/
      (DB row missing -> run 03_sync_db.py first)
    - skip if it is already staged in extract/from/
    - otherwise copy it into extract/from/

Copy only — data/ is never modified. The DB is only read here.
"""

import argparse
import shutil
import sqlite3

from common import (
    DATA_ROOT,
    DB_PATH,
    EXTRACT_FROM,
    RESOURCES_ROOT,
    SUBJECTS,
    parse_slug,
    pyq_index_map,
)


def in_db(cursor, ref, label: str, source_name: str) -> bool:
    cursor.execute(
        """
        SELECT r.id FROM resources r
        JOIN subjects s ON s.id = r.subject_id
        JOIN sources src ON src.id = r.source_id
        WHERE s.code = ? AND r.resource_type = ? AND src.name = ? AND r.label = ?
        """,
        (ref.code, ref.kind, source_name, label),
    )
    return cursor.fetchone() is not None


def data_slug(subject: str, kind_dir: str, stem: str) -> str | None:
    """Canonical slug for a PDF sitting in a data/ kind directory."""
    if kind_dir == "pyqs" or kind_dir.startswith("unit-"):
        return f"{subject}--{stem}"
    if kind_dir == "question-bank":
        return f"{subject}--question-bank"
    if kind_dir == "syllabus":
        return f"{subject}--syllabus"
    return None


def main(dry_run: bool, verbose: bool) -> None:
    index_map = pyq_index_map()
    counts = {"staged": 0, "in_db": 0, "published_no_row": 0, "already_staged": 0, "unrecognised": 0}

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    for year_dir in sorted(p for p in DATA_ROOT.glob("year-*") if p.is_dir()):
        for subject_dir in sorted(p for p in year_dir.iterdir() if p.is_dir()):
            subject = subject_dir.name
            if subject not in SUBJECTS:
                print(f"WARN unknown subject dir: {subject_dir}")
                continue
            for pdf in sorted(subject_dir.rglob("*.pdf")):
                if pdf.parent.name == "quantum":
                    continue
                slug = data_slug(subject, pdf.parent.name, pdf.stem)
                ref = parse_slug(slug) if slug else None
                if ref is None:
                    print(f"WARN unrecognised: {pdf}")
                    counts["unrecognised"] += 1
                    continue

                if ref.kind == "pyq":
                    idx = index_map.get((ref.subject, ref.year, ref.nn, ref.variant))
                    if idx is None:
                        print(f"WARN no index for {slug} — is data/ in sync?")
                        counts["unrecognised"] += 1
                        continue
                    label = f"{ref.year}-{idx}"
                    rel = ref.rel_path(pyq_label=label)
                else:
                    label = ref.label()
                    rel = ref.rel_path()

                source_name = ref.source_name()

                if in_db(cursor, ref, label, source_name):
                    if verbose:
                        print(f"in db: {rel}")
                    counts["in_db"] += 1
                    continue

                if (RESOURCES_ROOT / rel).exists():
                    print(f"WARN published but no DB row: {rel} — run 03_sync_db.py")
                    counts["published_no_row"] += 1
                    continue

                dest = EXTRACT_FROM / f"{slug}.pdf"
                if dest.exists():
                    if verbose:
                        print(f"already staged: {dest.name}")
                    counts["already_staged"] += 1
                    continue

                print(f"stage {pdf} -> extract/from/{dest.name}  ({ref.code} {ref.kind} '{label}')")
                if not dry_run:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(pdf, dest)
                counts["staged"] += 1

    conn.close()

    print(f"\n{'(dry run) ' if dry_run else ''}staged: {counts['staged']}, "
          f"already in db: {counts['in_db']}, already staged: {counts['already_staged']}, "
          f"published w/o row: {counts['published_no_row']}, unrecognised: {counts['unrecognised']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()
    main(args.dry_run, args.verbose)
