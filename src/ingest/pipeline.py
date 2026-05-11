from __future__ import annotations

from pathlib import Path

from src.embeddings.factory import build_embeddings
from src.ingest.loader import load_markdown_with_front_matter
from src.ingest.scanner import IndexState, scan_notes
from src.ingest.splitter import split_markdown_to_chunks
from src.store.qdrant_store import NotesQdrantStore


def run_index(config: dict, *, reset_state: bool = False) -> dict:
    notes_dir = Path(config["notes_dir"])
    state = IndexState(config.get("state_db", "index_state.db"))
    if reset_state:
        state.clear_all()

    embedding_cfg = config["embedding"]
    qdrant_cfg = config["qdrant"]
    splitter_cfg = config["splitter"]

    store = NotesQdrantStore(
        url=qdrant_cfg["url"],
        collection=qdrant_cfg["collection"],
        vector_size=embedding_cfg.get("dimensions", 1024),
        hnsw_m=qdrant_cfg.get("hnsw", {}).get("m", 16),
        hnsw_ef_construct=qdrant_cfg.get("hnsw", {}).get("ef_construct", 128),
    )
    if store.ensure_collection():
        state.clear_all()

    changes, deleted = scan_notes(notes_dir, state)
    for rel_path, doc_id in deleted:
        store.delete_by_doc_id(doc_id)
        state.remove(rel_path)

    embeddings = build_embeddings(embedding_cfg)

    indexed_chunks = 0
    indexed_files = 0
    for ch in changes:
        rel_path = str(ch.path.relative_to(notes_dir))
        metadata, body = load_markdown_with_front_matter(ch.path)
        tags = metadata.get("tags", [])
        if isinstance(tags, str):
            tags = [tags]
        if not isinstance(tags, list):
            tags = []

        chunks = split_markdown_to_chunks(
            rel_path=rel_path,
            doc_id=ch.doc_id,
            body=body,
            tags=tags,
            mtime=ch.mtime,
            chunk_size=splitter_cfg.get("chunk_size", 700),
            chunk_overlap=splitter_cfg.get("chunk_overlap", 100),
        )
        if not chunks:
            state.upsert(rel_path, ch.doc_id, ch.sha256, ch.mtime)
            continue

        if ch.change_type == "modified":
            store.delete_by_doc_id(ch.doc_id)

        texts = [c.content_for_embedding for c in chunks]
        vectors = embeddings.embed_documents(texts)
        store.upsert_chunks(chunks, vectors)

        state.upsert(rel_path, ch.doc_id, ch.sha256, ch.mtime)
        indexed_chunks += len(chunks)
        indexed_files += 1

    return {
        "changed_files": len(changes),
        "deleted_files": len(deleted),
        "indexed_files": indexed_files,
        "indexed_chunks": indexed_chunks,
    }
