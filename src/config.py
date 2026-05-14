from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv


def _resolve_config_file(config_path: str | Path) -> Path:
    """Resolve config path: cwd first, then repo root (parent of ``src/``)."""
    raw = Path(config_path)
    if raw.is_absolute():
        return raw.resolve()
    repo_root = Path(__file__).resolve().parents[1]
    candidates = [(Path.cwd() / raw).resolve(), (repo_root / raw).resolve()]
    seen: set[Path] = set()
    for path in candidates:
        if path in seen:
            continue
        seen.add(path)
        if path.is_file():
            return path
    tried = ", ".join(str(p) for p in candidates)
    raise FileNotFoundError(f"Config file not found: {raw} (tried: {tried})")


def load_config(config_path: str | Path = "config.yaml") -> dict[str, Any]:
    load_dotenv()
    path = _resolve_config_file(config_path)
    with path.open("r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    base = path.parent
    for key in ("notes_dir", "state_db"):
        if key not in cfg or not cfg[key]:
            continue
        p = Path(cfg[key])
        if not p.is_absolute():
            cfg[key] = str((base / p).resolve())
    return cfg
