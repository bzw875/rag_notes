from __future__ import annotations

import os

from langchain_openai import OpenAIEmbeddings


def build_dashscope_embeddings(config: dict) -> OpenAIEmbeddings:
    api_key = os.environ.get("DASHSCOPE_API_KEY")
    if not api_key:
        raise RuntimeError("DASHSCOPE_API_KEY is not set")

    return OpenAIEmbeddings(
        model=config["model"],
        api_key=api_key,
        base_url=config["base_url"],
        dimensions=config.get("dimensions", 1024),
        chunk_size=config.get("batch_size", 25),
        max_retries=config.get("max_retries", 5),
        # DashScope compatible-mode expects raw string inputs for embeddings.
        # Disable LangChain's token-length preprocessing to avoid sending token arrays.
        check_embedding_ctx_length=False,
        tiktoken_enabled=False,
    )
