from __future__ import annotations

from pathlib import Path
from typing import Any


def load_markdown_with_front_matter(path: Path) -> tuple[dict[str, Any], str]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    if not text.startswith("---\n"):
        return {}, text

    end_idx = text.find("\n---\n", 4)
    if end_idx == -1:
        return {}, text

    import yaml

    raw_yaml = text[4:end_idx]
    body = text[end_idx + 5 :]
    try:
        metadata = yaml.safe_load(raw_yaml) or {}
        if not isinstance(metadata, dict):
            metadata = {}
    except Exception:
        metadata = {}
    return metadata, body
