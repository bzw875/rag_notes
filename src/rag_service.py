from __future__ import annotations

from src.chain.qa_chain import answer_with_citations, build_llm
from src.config import load_config
from src.embeddings.factory import build_embeddings
from src.ingest.pipeline import run_index
from src.retrieve.retriever import NotesRetriever
from src.store.qdrant_store import NotesQdrantStore


def run_reindex(*, config_path: str = "config.yaml", reset_state: bool = False) -> dict:
    cfg = load_config(config_path)
    return run_index(cfg, reset_state=reset_state)


def run_ask(*, query: str, config_path: str = "config.yaml") -> dict:
    cfg = load_config(config_path)
    emb = build_embeddings(cfg["embedding"])
    store = NotesQdrantStore(
        url=cfg["qdrant"]["url"],
        collection=cfg["qdrant"]["collection"],
        vector_size=cfg["embedding"].get("dimensions", 1024),
        hnsw_m=cfg["qdrant"].get("hnsw", {}).get("m", 16),
        hnsw_ef_construct=cfg["qdrant"].get("hnsw", {}).get("ef_construct", 128),
    )
    retriever = NotesRetriever(store=store, embed_query=emb.embed_query)
    docs = retriever.retrieve(
        query=query,
        top_k=cfg["retriever"].get("top_k", 20),
        rerank_top_n=cfg["retriever"].get("rerank_top_n", 5),
    )
    llm = build_llm(cfg["llm"])
    return answer_with_citations(llm=llm, query=query, docs=docs)
