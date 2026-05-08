from __future__ import annotations

from langchain_core.embeddings import Embeddings

from src.embeddings.dashscope import build_dashscope_embeddings
from src.embeddings.minimax import build_minimax_embeddings
from src.embeddings.xfyun import build_xfyun_embeddings


def build_embeddings(config: dict) -> Embeddings:
    provider = (config.get("provider") or "dashscope").lower()
    if provider == "dashscope":
        return build_dashscope_embeddings(config)
    if provider == "minimax":
        return build_minimax_embeddings(config)
    if provider == "xfyun":
        return build_xfyun_embeddings(config)
    raise ValueError(f"Unsupported embedding provider: {provider}")
