"""Local Chroma collection with cosine distance."""
import chromadb

from rag.search import KeywordIndex, rrf
from rag.types import Hit

ERRATA_MARK = "errata"
BATCH = 1000
CANDIDATES = 30


class Store:
    def __init__(self, path: str):
        client = chromadb.PersistentClient(path=path)
        self.collection = client.get_or_create_collection(
            "documents", metadata={"hnsw:space": "cosine"}, embedding_function=None
        )
        self._keywords = None  # (chunk count, KeywordIndex)

    def count(self) -> int:
        return self.collection.count()

    def has(self, sha: str) -> bool:
        return bool(self.collection.get(where={"sha": sha}, limit=1)["ids"])

    def add(self, sha, name, chunks, vectors):
        try:
            for start in range(0, len(chunks), BATCH):
                part = chunks[start : start + BATCH]
                self.collection.add(
                    ids=[f"{sha[:16]}-{i}" for i in range(start, start + len(part))],
                    documents=[content for _, content in part],
                    embeddings=vectors[start : start + BATCH],
                    metadatas=[
                        {"sha": sha, "name": name, "page": page, "errata": ERRATA_MARK in name}
                        for page, _ in part
                    ],
                )
        except Exception:
            self.collection.delete(where={"sha": sha})  # a half-indexed file would be skipped forever
            raise

    def search(self, vector, k: int) -> list[Hit]:
        found = self.collection.query(query_embeddings=[vector], n_results=k)
        return [
            Hit(i, content, meta["name"], meta["page"], 1 - distance)
            for i, content, meta, distance in zip(
                found["ids"][0], found["documents"][0], found["metadatas"][0], found["distances"][0]
            )
        ]

    def keyword_search(self, query: str, k: int) -> list[Hit]:
        count = self.count()
        if self._keywords is None or self._keywords[0] != count:
            found = self.collection.get()
            hits = [
                Hit(i, content, meta["name"], meta["page"], 0.0)
                for i, content, meta in zip(found["ids"], found["documents"], found["metadatas"])
            ]
            self._keywords = count, KeywordIndex(hits)
        return self._keywords[1].search(query, k)

    def errata(self) -> list[Hit]:
        found = self.collection.get(where={"errata": True})
        return [
            Hit(i, content, meta["name"], meta["page"], 0.0)
            for i, content, meta in zip(found["ids"], found["documents"], found["metadatas"])
        ]


def retrieve(store, embed, settings, question: str) -> list[Hit]:
    """Nothing unless a chunk is similar enough; then vector and keyword rankings are fused.
    Errata ride along so corrections are never missed."""
    similar = [h for h in store.search(embed([question])[0], CANDIDATES) if h.score >= settings.score_threshold]
    if not similar:
        return []
    keyword = store.keyword_search(question, CANDIDATES)
    by_id = {h.id: h for h in keyword} | {h.id: h for h in similar}  # keeps the similarity score
    ids = rrf([[h.id for h in similar], [h.id for h in keyword]])[: settings.top_k]
    hits = [by_id[i] for i in ids]
    return hits + [h for h in store.errata() if h.id not in ids]
