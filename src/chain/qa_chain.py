from __future__ import annotations

import os

from langchain_anthropic import ChatAnthropic
from langchain_core.language_models.chat_models import BaseChatModel


def build_llm(config: dict) -> BaseChatModel:
    api_key = os.environ.get("ANTHROPIC_AUTH_TOKEN") or os.environ.get(
        "ANTHROPIC_API_KEY"
    )
    if not api_key:
        raise RuntimeError(
            "Set ANTHROPIC_AUTH_TOKEN or ANTHROPIC_API_KEY for the LLM"
        )
    base_url = os.environ.get("ANTHROPIC_BASE_URL") or config.get("base_url")
    model = os.environ.get("ANTHROPIC_MODEL") or config["model"]
    max_tokens = config.get("max_tokens", 4096)
    kwargs: dict = {
        "model": model,
        "anthropic_api_key": api_key,
        "temperature": config.get("temperature", 0.2),
        "max_tokens": max_tokens,
    }
    if base_url:
        kwargs["anthropic_api_url"] = base_url.rstrip("/")
    return ChatAnthropic(**kwargs)


def answer_with_citations(llm: BaseChatModel, query: str, docs: list[dict]) -> dict:
    context_parts = []
    citations = []
    for d in docs:
        path = d.get("path", "unknown")
        headings = d.get("headings") or []
        heading = headings[-1] if headings else d.get("title", "")
        content = d.get("content", "")
        context_parts.append(f"[{path}#{heading}]\n{content}")
        citations.append({"path": path, "heading": heading, "snippet": content[:160]})

    prompt = (
        "你是一个Markdown笔记问答助手。请严格依据提供的上下文回答。"
        "如果上下文不足，请明确说不知道。"
        "回答后必须给出引用，格式为[path#heading]。\n\n"
        f"问题: {query}\n\n"
        "上下文:\n"
        + "\n\n".join(context_parts)
    )
    resp = llm.invoke(prompt)
    answer = getattr(resp, "content", str(resp))
    return {"answer": answer, "citations": citations}
