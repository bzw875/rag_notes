from __future__ import annotations

from langchain_core.embeddings import Embeddings

from src.embeddings.ollama import build_ollama_embeddings


def build_embeddings(config: dict) -> Embeddings:
    provider = (config.get("provider") or "dashscope").lower()
    if provider == "ollama":
        return build_ollama_embeddings(config)
    raise ValueError(f"Unsupported embedding provider: {provider}")
