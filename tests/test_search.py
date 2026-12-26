from rag.config import Settings
from rag.ingest import is_old_standard
from rag.search import rrf, tokenize
from rag.store import Store, retrieve


def test_old_standard_table_pages_are_detected_but_citations_are_not():
    assert is_old_standard("2020 한국인 영양소 섭취기준 – 다량무기질\n보건복지부, 2020\n성별 연령")
    assert is_old_standard("2025 한국인 영양소 섭취기준 142 보건복지부, 2020 성별 연령 셀레늄")
    assert not is_old_standard("* 충분섭취량 기준: 2020 KDRI(보건복지부, 2020)")
    assert not is_old_standard("2025 한국인 영양소 섭취기준 – 다량무기질 보건복지부, 2025")


def test_tokenize_matches_age_ranges_written_either_way():
    assert "19-29" in tokenize("19~29세 남자의 칼슘")
    assert "19-29" in tokenize("| 남자 | 19-29 | 800 |")
    assert {"칼슘", "남자"} <= set(tokenize("19~29세 남자의 칼슘"))


def test_rrf_prefers_items_ranked_by_both():
    assert rrf([["a", "b", "c"], ["c", "d"]])[0] == "c"


def test_keyword_match_rescues_a_chunk_that_vector_search_ranks_low(tmp_path):
    store = Store(str(tmp_path))
    texts = ["영양소 일반 설명", "수분 섭취 설명", "식이섬유 설명", "| 여자 | 19-29 | 철 12 |"]
    vectors = [[1.0, 0.0], [0.99, 0.1], [0.98, 0.2], [0.6, 0.8]]
    store.add("a" * 64, "book.pdf", [(i, t) for i, t in enumerate(texts)], vectors)
    settings = Settings(score_threshold=0.5, top_k=2)
    hits = retrieve(store, lambda _: [[1.0, 0.0]], settings, "19~29세 여자 철")
    assert texts[3] in [h.content for h in hits]


def test_gate_stays_closed_even_when_keywords_match(tmp_path):
    store = Store(str(tmp_path))
    store.add("a" * 64, "book.pdf", [(1, "파이썬 정렬")], [[1.0, 0.0]])
    assert retrieve(store, lambda _: [[0.0, 1.0]], Settings(score_threshold=0.5), "파이썬 정렬") == []
