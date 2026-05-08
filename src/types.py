from dataclasses import dataclass, field
from typing import Any


@dataclass
class ChunkRecord:
    doc_id: str
    chunk_id: str
    path: str
    title: str
    headings: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    mtime: int = 0
    content: str = ""

    @property
    def content_for_embedding(self) -> str:
        heading_text = " / ".join(self.headings).strip()
        if heading_text:
            return f"{heading_text}\n\n{self.content}".strip()
        return self.content.strip()

    def payload(self) -> dict[str, Any]:
        return {
            "doc_id": self.doc_id,
            "chunk_id": self.chunk_id,
            "path": self.path,
            "title": self.title,
            "headings": self.headings,
            "tags": self.tags,
            "mtime": self.mtime,
            "content": self.content,
            "content_for_embedding": self.content_for_embedding,
        }
