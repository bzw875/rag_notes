from __future__ import annotations

from fastapi import Body, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.rag_service import run_ask, run_reindex

app = FastAPI(title="rag-notes")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:4173",
        "http://localhost:4173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ReindexRequest(BaseModel):
    config_path: str = Field(default="config.yaml", description="Path to YAML config")
    reset_state: bool = Field(
        default=False,
        description="Clear local index state before indexing (same as CLI --reset-state)",
    )


class AskRequest(BaseModel):
    query: str = Field(..., min_length=1, description="User question")
    config_path: str = Field(default="config.yaml", description="Path to YAML config")


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/reindex")
def reindex(body: ReindexRequest = Body(default_factory=ReindexRequest)):
    """Trigger incremental indexing (optionally reset sqlite state)."""
    try:
        return run_reindex(config_path=body.config_path, reset_state=body.reset_state)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e


@app.post("/ask")
def ask_post(body: AskRequest):
    """Ask a question; returns answer and citations as JSON."""
    try:
        return run_ask(query=body.query, config_path=body.config_path)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e


@app.get("/ask")
def ask_get(q: str, config_path: str = "config.yaml"):
    """Backward-compatible GET wrapper for short queries."""
    try:
        return run_ask(query=q, config_path=config_path)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e)) from e
