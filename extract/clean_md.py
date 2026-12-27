# Run command: uv run python extract/clean_md.py
"""Strip vlm.run response wrappers and <thought> blocks from extract/to/*.md.

Also reports files that still look broken after cleaning.
"""

import re
from pathlib import Path

TO_DIR = Path("extract/to")


def clean_markdown(text: str) -> str:
    """Remove <document>, <page> and <thought> wrappers, keep page content."""
    text = re.sub(r"<document\b[^>]*>", "", text)
    text = re.sub(r"</document>", "", text)
    text = re.sub(r"<page\b[^>]*>", "", text)
    text = re.sub(r"</page>", "", text)
    text = re.sub(r"<thought\b[^>]*>.*?</thought>", "", text, flags=re.S)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n"


def is_broken(text: str) -> bool:
    """True if the Markdown still has failed pages, None pages or leaked tags."""
    old_format = "## Page " in text
    return (
        "EXTRACTION FAILED" in text
        or "<thought" in text
        or "<document" in text
        or (old_format and re.search(r"(?m)^\s*None\s*$", text) is not None)
    )


def main() -> None:
    changed = 0
    broken = []
    for path in sorted(TO_DIR.glob("*.md")):
        old = path.read_text(encoding="utf-8", errors="replace")
        new = clean_markdown(old)
        if new != old:
            path.write_text(new, encoding="utf-8")
            changed += 1
        if is_broken(new):
            broken.append(path.name)

    print(f"cleaned: {changed}, broken: {len(broken)}")
    for name in broken:
        print(f"  broken: {name}")


if __name__ == "__main__":
    main()
