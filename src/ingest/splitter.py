from __future__ import annotations

from pathlib import Path

from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

from src.types import ChunkRecord


def _derive_title(rel_path: str, body: str) -> str:
    for line in body.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return Path(rel_path).stem


def split_markdown_to_chunks(
    rel_path: str,
    doc_id: str,
    body: str,
    tags: list[str],
    mtime: int,
    chunk_size: int,
    chunk_overlap: int,
) -> list[ChunkRecord]:
    title = _derive_title(rel_path, body)
    headers = [("#", "h1"), ("##", "h2"), ("###", "h3")]
    header_splitter = MarkdownHeaderTextSplitter(headers_to_split_on=headers, strip_headers=False)
    first_pass = header_splitter.split_text(body)

    recursive = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", "。", "！", "？", ". ", " ", ""],
    )

    chunks: list[ChunkRecord] = []
    idx = 0
    for section in first_pass:
        section_text = section.page_content.strip()
        if not section_text:
            continue

        headings = [
            section.metadata.get("h1", "").strip(),
            section.metadata.get("h2", "").strip(),
            section.metadata.get("h3", "").strip(),
        ]
        headings = [h for h in headings if h]

        sub_texts = recursive.split_text(section_text)
        for st in sub_texts:
            content = st.strip()
            if not content:
                continue
            chunk_id = f"{doc_id}#{idx}"
            chunks.append(
                ChunkRecord(
                    doc_id=doc_id,
                    chunk_id=chunk_id,
                    path=rel_path,
                    title=title,
                    headings=headings,
                    tags=tags,
                    mtime=mtime,
                    content=content,
                )
            )
            idx += 1

    return chunks
