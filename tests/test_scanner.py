from pathlib import Path

from src.ingest.scanner import IndexState, scan_notes


def test_scan_detects_added(tmp_path: Path):
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "a.md").write_text("# A", encoding="utf-8")

    state = IndexState(tmp_path / "state.db")
    changes, deleted = scan_notes(notes, state)

    assert len(changes) == 1
    assert changes[0].change_type == "added"
    assert deleted == []
