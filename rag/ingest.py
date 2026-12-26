"""PDF -> (page, chunk) -> embeddings -> store. Tables become markdown with their header repeated."""
import hashlib
import re

import pymupdf

from rag.tables import ruled_rows

CHUNK_SIZE = 600
CHUNK_OVERLAP = 100
TABLE_CHUNK_SIZE = 1200
MIN_TEXT_CHARS = 50
TITLE_CHARS = 150
MAX_HEADER_ROWS = 6
# the stamp printed on a table; "(보건복지부, 2020)" is a citation in body text
OLD_TABLE_STAMP = re.compile(r"(?<!\()보건복지부\s*,\s*2020(?!\))")


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    text = text.strip()
    if not text:
        return []
    chunks, start = [], 0
    while True:
        chunks.append(text[start : start + size])
        if start + size >= len(text):
            return chunks
        start += size - overlap


def split_table(rows: list[list], max_chars: int = TABLE_CHUNK_SIZE) -> list[str]:
    """`rows` from ruled_rows, or from PyMuPDF where merged cells are None."""
    width = max((len(r) for r in rows), default=0)
    used = [j for j in range(width) if any(j < len(r) and r[j] for r in rows)]  # drop empty columns
    rows = [[r[j] if j < len(r) else None for j in used] for r in rows]
    # header = leading rows without any digit
    n = 0
    while n < min(MAX_HEADER_ROWS, len(rows) - 1) and not any(ch.isdigit() for c in rows[n] for ch in (c or "")):
        n += 1
    for i, row in enumerate(rows):
        for j in range(1, len(row)):
            if i < n and row[j] is None:
                row[j] = row[j - 1]  # header cell spanning columns
        if i >= n and i > 0 and row and row[0] is None:
            row[0] = rows[i - 1][0]  # group label spanning rows

    def line(row):
        return "| " + " | ".join((c or "").replace("\n", " ").strip() for c in row) + " |"

    header = "\n".join(line(r) for r in rows[:n])
    chunks, body = [], []
    for row in map(line, rows[n:]):
        if body and len("\n".join([header, *body, row])) > max_chars:
            chunks.append("\n".join(filter(None, [header, *body])))
            body = []
        body.append(row)
    if body:
        chunks.append("\n".join(filter(None, [header, *body])))
    return chunks


def is_old_standard(text: str) -> bool:
    """Appendix pages reprinting the 2020 tables; their numbers would pass as current ones."""
    text = " ".join(text.split())
    return bool(OLD_TABLE_STAMP.search(text)) and "성별" in text


def read_pdf(data: bytes):
    """Returns ([(page_number, chunk)], skipped_pages): image-only and 2020-table pages."""
    chunks, skipped = [], []
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        for number, page in enumerate(doc, 1):
            raw = page.get_text()
            if is_old_standard(raw) or (len(raw.strip()) < MIN_TEXT_CHARS and page.get_images()):
                skipped.append(number)
                continue
            tables = page.find_tables().tables
            boxes = [pymupdf.Rect(t.bbox) for t in tables]
            text = "".join(
                b[4]
                for b in page.get_text("blocks")
                if not any(box.contains(pymupdf.Point((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)) for box in boxes)
            ).replace("\x00", "")
            chunks += [(number, c) for c in chunk_text(text)]
            drawings = page.get_drawings() if tables else []  # slow, so read once per page
            title = " ".join(text.split())[:TITLE_CHARS]  # tells the chunk what the numbers are about
            for table in tables:
                chunks += [(number, f"{title}\n{part}".strip()) for part in split_table(ruled_rows(page, table.bbox, drawings) or table.extract())]
    return chunks, skipped


def index_file(name: str, data: bytes, store, embed):
    """Returns (chunks_added, skipped_pages). Already-indexed files add nothing."""
    sha = hashlib.sha256(data).hexdigest()
    if store.has(sha):
        return 0, []
    chunks, skipped = read_pdf(data)
    if chunks:
        store.add(sha, name, chunks, embed([c for _, c in chunks]))
    return len(chunks), skipped
