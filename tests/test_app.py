"""Screen messages with fake services, no API calls."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import rag.config
import rag.services
from rag.graph import build_graph
from rag.types import Evaluation, Hit

APP = str(Path(__file__).resolve().parent.parent / "app.py")


class Store:
    def count(self):
        return 1


@pytest.mark.parametrize("draft,score,expected", [
    ("800 mg [1]", 5, "800 mg"),
    ("NO_ANSWER", 5, "관련 자료가 없습니다"),
    ("지어낸 답", 1, "답변을 보여드리지 않습니다"),
])
def test_screen(monkeypatch, draft, score, expected):
    hit = Hit("1", "칼슘 800 mg", "a.pdf", 1, 0.9)
    graph = build_graph(
        lambda q: [hit],
        lambda *a: draft,
        lambda *a: Evaluation(groundedness=score, relevance=score, unsupported_claims=[], feedback=""),
    )
    monkeypatch.setattr(rag.config, "missing_keys", lambda: [])
    monkeypatch.setattr(rag.services, "create_services", lambda: (None, Store(), None, graph))
    import streamlit as st
    st.cache_resource.clear()

    app = AppTest.from_file(APP, default_timeout=30).run()
    app.chat_input[0].set_value("칼슘?").run()

    assert not app.exception
    shown = " ".join(e.value for e in [*app.markdown, *app.info, *app.warning])
    assert expected in shown
    if draft == "지어낸 답":
        assert draft not in shown
