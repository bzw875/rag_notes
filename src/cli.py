from __future__ import annotations

import json

import typer

from src.chain.qa_chain import answer_with_citations, build_llm
from src.config import load_config
from src.embeddings.factory import build_embeddings
from src.ingest.pipeline import run_index
from src.retrieve.retriever import NotesRetriever
from src.store.qdrant_store import NotesQdrantStore

app = typer.Typer(no_args_is_help=True)


@app.command("index")
def index_cmd(
    config: str = "config.yaml",
    reset_state: bool = typer.Option(
        False,
        "--reset-state",
        help="Clear local index_state.db before indexing; use when Qdrant is empty but sqlite still thinks files are indexed.",
    ),
):
    cfg = load_config(config)
    result = run_index(cfg, reset_state=reset_state)
    typer.echo(json.dumps(result, ensure_ascii=False, indent=2))


@app.command("ask")
def ask_cmd(query: str, config: str = "config.yaml"):
    cfg = load_config(config)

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
    result = answer_with_citations(llm=llm, query=query, docs=docs)
    typer.echo(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    app()
