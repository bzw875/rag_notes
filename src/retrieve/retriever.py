from __future__ import annotations

from src.retrieve.reranker import rerank_naive
from src.store.qdrant_store import NotesQdrantStore


class NotesRetriever:
    def __init__(self, store: NotesQdrantStore, embed_query) -> None:
        self.store = store
        self.embed_query = embed_query

    def retrieve(self, query: str, top_k: int = 20, rerank_top_n: int = 5) -> list[dict]:
        vector = self.embed_query(query)
        hits = self.store.search(query_vector=vector, top_k=top_k)
        payloads = [h.payload for h in hits if h.payload]
        return rerank_naive(query, payloads, rerank_top_n)
