from __future__ import annotations

import json

import typer

from src.rag_service import run_ask, run_reindex

app = typer.Typer(no_args_is_help=True)


@app.command("index")
def index_cmd(
    config: str = "config.yaml",
    reset_state: bool = typer.Option(
        False,
        "--reset-state",
        help="Clear local index_state.db before indexing; use when Qdrant is empty but sqlite still thinks files are indexed.",
    ),
):
    result = run_reindex(config_path=config, reset_state=reset_state)
    typer.echo(json.dumps(result, ensure_ascii=False, indent=2))


@app.command("ask")
def ask_cmd(query: str, config: str = "config.yaml"):
    result = run_ask(query=query, config_path=config)
    typer.echo(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    app()
