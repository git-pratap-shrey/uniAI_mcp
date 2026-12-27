# Run command: uv run python ingest/03_sync_db.py [--dry-run] [--prune]
"""
Scan resources/ and sync the DB to match what is on disk.

Walks RESOURCES_ROOT/{board}/{year}/{code}/{type}/..., derives for every .md:
    subject_id  from the code dir        (must exist in subjects — no auto-create)
    source      notes -> slug map (get-or-create), pyq/question_bank/syllabus -> AKTU
    label       notes -> 'Unit {n}', pyq -> filename stem, others -> ''
    file_path   relative to RESOURCES_ROOT, forward slashes

and upserts a resources row keyed on UNIQUE(subject, type, source, label).

--prune also deletes rows whose file_path no longer exists on disk;
without it, dead rows are only reported.
"""

import argparse
import re
import sqlite3

from common import DB_PATH, RESOURCES_ROOT, SOURCES, DEFAULT_SOURCE_BY_KIND

RE_UNIT_DIR = re.compile(r"^unit(\d+)$")


def get_or_create_source(cursor, name: str) -> int:
    cursor.execute("SELECT id FROM sources WHERE name = ?", (name,))
    row = cursor.fetchone()
    if row:
        return row[0]
    cursor.execute("INSERT INTO sources (name) VALUES (?)", (name,))
    return cursor.lastrowid


def scan(dry_run: bool, stats: dict) -> None:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    for board_dir in sorted(p for p in RESOURCES_ROOT.iterdir() if p.is_dir()):
        for year_dir in sorted(p for p in board_dir.iterdir() if p.is_dir()):
            if not year_dir.name.isdigit():
                print(f"WARN non-numeric year dir: {year_dir}")
                continue
            for code_dir in sorted(p for p in year_dir.iterdir() if p.is_dir()):
                cursor.execute("SELECT id FROM subjects WHERE code = ?", (code_dir.name,))
                row = cursor.fetchone()
                if not row:
                    print(f"ERROR subject not in DB: {code_dir.name}")
                    stats["errors"] += 1
                    continue
                subject_id = row[0]

                for type_dir in sorted(p for p in code_dir.iterdir() if p.is_dir()):
                    if type_dir.name not in ("syllabus", "notes", "pyq", "question_bank"):
                        print(f"WARN unknown type dir: {type_dir}")
                        continue
                    pattern = "**/*.md" if type_dir.name == "notes" else "*.md"
                    for f in sorted(type_dir.glob(pattern)):
                        if type_dir.name == "notes":
                            m = RE_UNIT_DIR.match(f.parent.name)
                            if not m:
                                print(f"WARN notes outside unit dir: {f.relative_to(RESOURCES_ROOT)}")
                                stats["errors"] += 1
                                continue
                            label = f"Unit {m.group(1)}"
                            stem = f.stem
                            if stem in SOURCES:
                                source_name = SOURCES[stem]
                            elif len(stem) > 4 and stem[:-4] in SOURCES:
                                source_name = f"{SOURCES[stem[:-4]]} ({stem[-4:]})"
                            else:
                                source_name = stem.capitalize()
                                print(f"WARN unknown source slug '{stem}' -> source '{source_name}'")
                        else:
                            label = f.stem if type_dir.name == "pyq" else ""
                            source_name = DEFAULT_SOURCE_BY_KIND[type_dir.name]

                        rel = f.relative_to(RESOURCES_ROOT).as_posix()

                        source_id = get_or_create_source(cursor, source_name)
                        cursor.execute(
                            """
                            SELECT id FROM resources
                            WHERE subject_id = ? AND resource_type = ? AND source_id = ? AND label = ?
                            """,
                            (subject_id, type_dir.name, source_id, label),
                        )
                        existing = cursor.fetchone()
                        action = "update" if existing else "insert"

                        if dry_run:
                            print(f"{action}: {rel}  ({code_dir.name} {type_dir.name} '{label}' [{source_name}])")
                        else:
                            cursor.execute(
                                """
                                INSERT INTO resources
                                    (subject_id, resource_type, source_id, label, file_path)
                                VALUES (?, ?, ?, ?, ?)
                                ON CONFLICT(subject_id, resource_type, source_id, label)
                                DO UPDATE SET file_path = excluded.file_path
                                """,
                                (subject_id, type_dir.name, source_id, label, rel),
                            )
                        stats[action] = stats.get(action, 0) + 1

    if not dry_run:
        conn.commit()
    conn.close()


def prune(dry_run: bool, stats: dict) -> None:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, file_path FROM resources")
    dead = [(rid, fp) for rid, fp in cursor.fetchall() if not (RESOURCES_ROOT / fp).exists()]

    for rid, fp in dead:
        verb = "pruned" if not dry_run else "would prune"
        print(f"{verb}: {fp}")
        if not dry_run:
            cursor.execute("DELETE FROM resources WHERE id = ?", (rid,))
        stats["pruned"] += 1

    if not dry_run and dead:
        conn.commit()
    conn.close()


def main(dry_run: bool, do_prune: bool) -> None:
    stats: dict = {"errors": 0, "pruned": 0}
    scan(dry_run, stats)
    prune(dry_run, stats)

    print(f"\n{'(dry run) ' if dry_run else ''}inserted: {stats.get('insert', 0)}, "
          f"updated: {stats.get('update', 0)}, pruned: {stats.get('pruned', 0)}, "
          f"errors: {stats['errors']}")

    if not dry_run:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT s.code, r.resource_type, COUNT(*)
            FROM resources r JOIN subjects s ON r.subject_id = s.id
            GROUP BY s.code, r.resource_type ORDER BY s.code, r.resource_type
            """
        )
        print("\n--- DB summary ---")
        for code, rtype, n in cursor.fetchall():
            print(f"  {code:9} {rtype:14} {n}")
        conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--prune", action="store_true", help="delete rows whose file_path is gone")
    args = parser.parse_args()
    main(args.dry_run, args.prune)
