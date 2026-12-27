# Run command: uv run python extract/extract_vlm.py
"""Extract PDFs to Markdown with vlm.run (nemotron-3.5-parse).

Reads every PDF in extract/from/, sends it to the vlm.run Gateway,
and writes Markdown to extract/to/{name}.md. Existing .md files are skipped.
PDFs longer than 128 pages are sent in page ranges.
"""

import base64
import logging
import os
import sys
import time
from pathlib import Path

import pymupdf
from dotenv import load_dotenv
from openai import OpenAI

from clean_md import clean_markdown

logging.basicConfig(level=logging.INFO, stream=sys.stderr)
logger = logging.getLogger(__name__)

load_dotenv()

BASE_URL  = "https://gateway.vlm.run/openai"
API_KEY   = os.environ.get("VLM_API_KEY")
if not API_KEY:
    sys.exit("VLM_API_KEY is not set in the environment or .env")
MODEL     = "nvidia/nemotron-3.5-parse"
FROM_DIR  = Path("extract/from")
TO_DIR    = Path("extract/to")
CHUNK     = 128       # max pages per request
RETRIES   = 3

TO_DIR.mkdir(parents=True, exist_ok=True)

client = OpenAI(base_url=BASE_URL, api_key=API_KEY)

total_cost = 0.0
failed = []


class CreditExhausted(Exception):
    pass


def extract_chunk(b64: str, pages: range | None, name: str) -> tuple[str, float]:
    """Send one request (whole PDF or a page range). Retry temporary errors."""
    extra = {"method": "markdown"}
    if pages is not None:
        extra["document_pages"] = [[pages.start, pages.stop]]

    for attempt in range(1, RETRIES + 1):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=[{
                    "role": "user",
                    "content": [{
                        "type": "document_url",
                        "document_url": {"url": f"data:application/pdf;base64,{b64}"},
                    }],
                }],
                extra_body=extra,
            )
            content = response.choices[0].message.content or ""
            cost = getattr(response.usage, "cost", None) or 0.0
            return content, cost
        except Exception as exc:
            status = getattr(exc, "status_code", None)
            if status == 402:
                raise CreditExhausted(str(exc)) from exc
            if status == 400 or attempt == RETRIES:
                raise
            wait = 5 * attempt
            logger.warning(f"  {name}: {exc} — retry {attempt}/{RETRIES} in {wait}s")
            time.sleep(wait)

    raise RuntimeError("unreachable")


for filename in sorted(FROM_DIR.iterdir()):
    if filename.suffix.lower() != ".pdf":
        continue
    name = filename.stem
    out_path = TO_DIR / f"{name}.md"

    if out_path.exists():
        logger.info(f"Skipping {filename.name} — already extracted")
        continue

    doc = pymupdf.open(filename)
    npages = len(doc)
    doc.close()
    b64 = base64.b64encode(filename.read_bytes()).decode()
    logger.info(f"Extracting {filename.name} ({npages} pages) …")

    parts = []
    cost = 0.0
    try:
        if npages <= CHUNK:
            text, c = extract_chunk(b64, None, filename.name)
            parts.append(text)
            cost += c
        else:
            for start in range(0, npages, CHUNK):
                pages = range(start, min(start + CHUNK, npages))
                logger.info(f"  pages {pages.start}-{pages.stop - 1}")
                text, c = extract_chunk(b64, pages, filename.name)
                parts.append(text)
                cost += c
    except CreditExhausted as exc:
        logger.error(f"Credits exhausted at {filename.name}: {exc}")
        break
    except Exception as exc:
        logger.error(f"Failed {filename.name}: {exc}")
        failed.append(filename.name)
        continue

    out_path.write_text(clean_markdown("\n".join(parts)), encoding="utf-8")
    total_cost += cost
    logger.info(f"  wrote {out_path} (cost: {cost:.6f})")

logger.info(f"Done. Total cost: {total_cost:.6f}")
if failed:
    logger.warning(f"Failed PDFs ({len(failed)}): {failed}")
