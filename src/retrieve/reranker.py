from __future__ import annotations


def rerank_naive(query: str, payloads: list[dict], top_n: int) -> list[dict]:
    q_words = set(query.lower().split())

    def score(item: dict) -> int:
        text = item.get("content", "").lower()
        return sum(1 for w in q_words if w in text)

    ranked = sorted(payloads, key=score, reverse=True)
    return ranked[:top_n]
