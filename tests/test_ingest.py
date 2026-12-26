import pymupdf

from rag.ingest import chunk_text, index_file, read_pdf, split_table


def test_chunk_text_overlaps_and_covers():
    chunks = chunk_text("abcdefghij", size=4, overlap=1)
    assert chunks == ["abcd", "defg", "ghij"]
    assert chunk_text("   ") == []


def test_split_table_repeats_multi_row_header_and_fills_merged_cells():
    rows = [
        ["성별", "연령", "칼슘 (mg)", None],
        [None, None, "권장", "상한"],
        ["남자", "19-29", "800", "2,500"],
        [None, "30-49", "800", "2,500"],
    ]
    chunks = split_table(rows, max_chars=60)
    assert len(chunks) == 2
    for chunk in chunks:
        assert "칼슘 (mg)" in chunk and "상한" in chunk
    assert "| 남자 | 30-49 |" in chunks[1]


def pdf_bytes():
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 60), "Calcium intake table")
    for x in (72, 172, 272):
        page.draw_line((x, 100), (x, 160))
    for y in (100, 130, 160):
        page.draw_line((72, y), (272, y))
    for x, y, text in [(80, 120, "age"), (180, 120, "mg"), (80, 150, "19-29"), (180, 150, "800")]:
        page.insert_text((x, y), text)
    return doc.tobytes()


def test_read_pdf_keeps_table_once_with_title():
    chunks, skipped = read_pdf(pdf_bytes())
    tables = [c for _, c in chunks if "|" in c]
    assert len(tables) == 1 and "Calcium intake table" in tables[0] and "| 19-29 | 800 |" in tables[0]
    assert sum(c.count("19-29") for _, c in chunks) == 1
    assert skipped == []


class FakeStore:
    def __init__(self):
        self.rows = []

    def has(self, sha):
        return any(r["sha"] == sha for r in self.rows)

    def add(self, sha, name, chunks, vectors):
        self.rows += [{"sha": sha, "name": name, "page": p, "content": c} for p, c in chunks]


def test_index_file_skips_duplicates():
    store = FakeStore()
    embed = lambda texts: [[1.0]] * len(texts)
    data = pdf_bytes()  # each call to pdf_bytes() yields different file IDs
    count, _ = index_file("a.pdf", data, store, embed)
    assert count == len(store.rows) > 0
    assert index_file("a.pdf", data, store, embed)[0] == 0
