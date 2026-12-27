# Run command: uv run python ingest/02_publish.py [--dry-run]
"""
Copy OCR output from extract/to/ into resources/ at the canonical location.
No DB access — publishing is files-only; run 03_sync_db.py afterwards.

For every .md in extract/to/, parse the canonical slug (see common.py) and
copy it to its resources/ destination:

    - skip if the destination already holds identical content
    - otherwise copy (the newer OCR output wins)
    - files that don't parse, or whose PYQ slot isn't in the data/ index,
      are reported and skipped, never guessed
"""

import argparse
import filecmp
import shutil

from common import EXTRACT_TO, RESOURCES_ROOT, parse_slug, pyq_index_map


def main(dry_run: bool) -> None:
    index_map = pyq_index_map()
    counts = {"published": 0, "identical": 0, "unrecognised": 0, "no_index": 0}

    for md in sorted(EXTRACT_TO.glob("*.md")):
        ref = parse_slug(md.stem)
        if ref is None:
            print(f"WARN unrecognised slug: {md.name}")
            counts["unrecognised"] += 1
            continue

        if ref.kind == "pyq":
            idx = index_map.get((ref.subject, ref.year, ref.nn, ref.variant))
            if idx is None:
                print(f"WARN not in data/ index: {md.name}")
                counts["no_index"] += 1
                continue
            rel = ref.rel_path(pyq_label=f"{ref.year}-{idx}")
        else:
            rel = ref.rel_path()

        dest = RESOURCES_ROOT / rel
        if dest.exists() and filecmp.cmp(md, dest, shallow=False):
            counts["identical"] += 1
            continue

        print(f"publish {md.name} -> {rel}")
        if not dry_run:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(md, dest)
        counts["published"] += 1

    print(f"\n{'(dry run) ' if dry_run else ''}published: {counts['published']}, "
          f"identical: {counts['identical']}, unrecognised: {counts['unrecognised']}, "
          f"no index: {counts['no_index']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    main(args.dry_run)
