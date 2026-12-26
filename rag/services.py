from functools import partial

from rag.config import Settings
from rag.graph import build_graph
from rag.llm import LLM
from rag.store import Store, retrieve


def create_services():
    """Returns (settings, store, llm, graph)."""
    settings = Settings()
    store, llm = Store(settings.chroma_dir), LLM(settings)
    graph = build_graph(partial(retrieve, store, llm.embed, settings), llm.generate, llm.evaluate)
    return settings, store, llm, graph
