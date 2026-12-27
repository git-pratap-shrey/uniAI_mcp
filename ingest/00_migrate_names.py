# Run command: uv run python ingest/00_migrate_names.py [--dry-run]
"""
One-off migration: rename legacy resources/ filenames to the canonical scheme
(see common.py). Files only — the DB is updated afterwards by 03_sync_db.py.

    syllabus/{any}.md               -> syllabus/syllabus.md
    question_bank/{any}.md          -> question_bank/question-bank.md
    notes/unit{n}/gateway-classes.md -> notes/unit{n}/gateway.md

PYQ files already follow the canonical {year}-{idx}.md scheme.
Delete this script once it has been run.
"""

import argparse

from common import RESOURCES_ROOT

NOTES_RENAMES = {"gateway-classes": "gateway"}


def rename(f, dest, dry_run: bool, counts: dict) -> None:
    if f.name == dest.name:
        return
    if dest.exists():
        print(f"SKIP (dest exists): {f.relative_to(RESOURCES_ROOT)} — resolve manually")
        counts["skipped"] += 1
        return
    print(f"rename {f.relative_to(RESOURCES_ROOT)} -> {dest.name}")
    if not dry_run:
        f.rename(dest)
    counts["renamed"] += 1


def main(dry_run: bool) -> None:
    counts = {"renamed": 0, "skipped": 0}
    for code_dir in sorted(p for p in RESOURCES_ROOT.glob("AKTU/*/*") if p.is_dir()):
        for kind in ("syllabus", "question_bank"):
            kind_dir = code_dir / kind
            if not kind_dir.is_dir():
                continue
            fixed_name = "syllabus.md" if kind == "syllabus" else "question-bank.md"
            for f in sorted(kind_dir.glob("*.md")):
                rename(f, kind_dir / fixed_name, dry_run, counts)
        notes_dir = code_dir / "notes"
        if not notes_dir.is_dir():
            continue
        for unit_dir in sorted(p for p in notes_dir.iterdir() if p.is_dir()):
            for f in sorted(unit_dir.glob("*.md")):
                new_stem = NOTES_RENAMES.get(f.stem)
                if new_stem:
                    rename(f, unit_dir / f"{new_stem}.md", dry_run, counts)

    print(f"\n{'(dry run) ' if dry_run else ''}renamed: {counts['renamed']}, skipped: {counts['skipped']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    main(args.dry_run)
