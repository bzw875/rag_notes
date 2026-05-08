from __future__ import annotations

import uuid
from typing import Iterable

from qdrant_client import QdrantClient
from qdrant_client.http.models import (
    Distance,
    FieldCondition,
    Filter,
    HnswConfigDiff,
    MatchValue,
    PayloadSchemaType,
    PointStruct,
    Range,
    VectorParams,
)

from src.types import ChunkRecord


class NotesQdrantStore:
    def __init__(self, url: str, collection: str, vector_size: int, hnsw_m: int, hnsw_ef_construct: int) -> None:
        self.client = QdrantClient(url=url)
        self.collection = collection
        self.vector_size = vector_size
        self.hnsw_m = hnsw_m
        self.hnsw_ef_construct = hnsw_ef_construct

    def ensure_collection(self) -> None:
        cols = [c.name for c in self.client.get_collections().collections]
        if self.collection not in cols:
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config=VectorParams(size=self.vector_size, distance=Distance.COSINE),
                hnsw_config=HnswConfigDiff(m=self.hnsw_m, ef_construct=self.hnsw_ef_construct),
            )
            self.client.create_payload_index(self.collection, "doc_id", field_schema=PayloadSchemaType.KEYWORD)
            self.client.create_payload_index(self.collection, "tags", field_schema=PayloadSchemaType.KEYWORD)
            self.client.create_payload_index(self.collection, "mtime", field_schema=PayloadSchemaType.INTEGER)

    def delete_by_doc_id(self, doc_id: str) -> None:
        self.client.delete(
            collection_name=self.collection,
            points_selector=Filter(must=[FieldCondition(key="doc_id", match=MatchValue(value=doc_id))]),
        )

    def upsert_chunks(self, chunks: Iterable[ChunkRecord], vectors: list[list[float]]) -> None:
        points: list[PointStruct] = []
        for chunk, vec in zip(chunks, vectors, strict=False):
            # Qdrant point id must be uint or UUID; derive a stable UUID from chunk_id.
            point_id = str(uuid.uuid5(uuid.NAMESPACE_URL, chunk.chunk_id))
            points.append(PointStruct(id=point_id, vector=vec, payload=chunk.payload()))
        if points:
            self.client.upsert(collection_name=self.collection, points=points)

    def search(
        self,
        query_vector: list[float],
        top_k: int,
        tags: list[str] | None = None,
        path_prefix: str | None = None,
        mtime_from: int | None = None,
        mtime_to: int | None = None,
    ):
        must = []
        if tags:
            for tag in tags:
                must.append(FieldCondition(key="tags", match=MatchValue(value=tag)))
        if path_prefix:
            must.append(FieldCondition(key="path", match=MatchValue(value=path_prefix)))
        if mtime_from is not None or mtime_to is not None:
            must.append(
                FieldCondition(
                    key="mtime",
                    range=Range(gte=mtime_from, lte=mtime_to),
                )
            )
        filt = Filter(must=must) if must else None
        return self.client.search(
            collection_name=self.collection,
            query_vector=query_vector,
            query_filter=filt,
            limit=top_k,
            with_payload=True,
        )
