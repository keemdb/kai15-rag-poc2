from rag.config import Settings
from rag.store import Store, retrieve


def make_store(tmp_path):
    store = Store(str(tmp_path))
    store.add("a" * 64, "book.pdf", [(1, "calcium"), (2, "sodium")], [[1.0, 0.0], [0.0, 1.0]])
    store.add("b" * 64, "kdri_errata.pdf", [(1, "fix")], [[-1.0, 0.0]])
    return store


def test_threshold_filters_and_errata_ride_along(tmp_path):
    settings = Settings(score_threshold=0.5)
    hits = retrieve(make_store(tmp_path), lambda texts: [[1.0, 0.0]], settings, "q")
    assert [h.content for h in hits] == ["calcium", "fix"]


def test_nothing_above_threshold_returns_nothing(tmp_path):
    settings = Settings(score_threshold=0.5)
    assert retrieve(make_store(tmp_path), lambda texts: [[0.0, -1.0]], settings, "q") == []


def test_has(tmp_path):
    store = make_store(tmp_path)
    assert store.has("a" * 64) and not store.has("c" * 64)
