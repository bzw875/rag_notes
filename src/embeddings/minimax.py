from __future__ import annotations

import os

from langchain_openai import OpenAIEmbeddings


def build_minimax_embeddings(config: dict) -> OpenAIEmbeddings:
    api_key = os.environ.get("MINIMAX_API_KEY")
    if not api_key:
        raise RuntimeError("MINIMAX_API_KEY is not set")

    return OpenAIEmbeddings(
        model=config["model"],
        api_key=api_key,
        base_url=config.get("base_url", "https://api.minimax.chat/v1"),
        dimensions=config.get("dimensions", 1024),
        chunk_size=config.get("batch_size", 25),
        max_retries=config.get("max_retries", 5),
        # Like DashScope: avoid sending pre-tokenized int arrays as `input`; some APIs return empty `data`.
        check_embedding_ctx_length=False,
        tiktoken_enabled=False,
    )
