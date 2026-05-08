from __future__ import annotations

import os

from langchain_openai import ChatOpenAI


def build_llm(config: dict) -> ChatOpenAI:
    api_key = os.environ.get("DASHSCOPE_API_KEY")
    if not api_key:
        raise RuntimeError("DASHSCOPE_API_KEY is not set")
    return ChatOpenAI(
        model=config["model"],
        api_key=api_key,
        base_url=config["base_url"],
        temperature=config.get("temperature", 0.2),
    )


def answer_with_citations(llm: ChatOpenAI, query: str, docs: list[dict]) -> dict:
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
