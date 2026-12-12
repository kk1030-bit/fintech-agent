"""build_freeze.py --verify --stage1 (decision 68, 12/12): after the freeze ends, stage 1 (cases, data, tools,
rubric) is still checked, and Agent-code changes are listed without failing. Plain --verify and --strict still fail
on them, because stage 2 was locked on 11/15."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_freeze as bf  # noqa: E402


def isolate(monkeypatch, changed: set[str]) -> None:
    """Only the listed files count as changed; raw files always match (the real tree does not matter here)."""
    monkeypatch.setattr(bf, "_changed", lambda entries: [e["path"] for e in entries if e["path"] in changed])
    raw = {ROOT / r["file"]: r["sha256"] for r in bf.load("data/v12-frozen-manifest.json")["raw_files"]}
    monkeypatch.setattr(bf, "sha256_raw", lambda p: raw.get(p, ""))


def test_stage1_check_lists_agent_changes_without_failing(monkeypatch, capsys):
    isolate(monkeypatch, {"agents/research_graph.py"})
    assert bf.verify(stage1_only=True) == 0
    out = capsys.readouterr().out
    assert "第一段凍結紀錄一致" in out and "~ agents/research_graph.py" in out
    assert bf.verify() == 1 and bf.verify(strict=True) == 1  # stage 2 is locked: these still fail


def test_stage1_check_still_fails_on_a_stage1_file(monkeypatch, capsys):
    isolate(monkeypatch, {"agents/research_graph.py", "agents/calculator.py"})
    assert bf.verify(stage1_only=True) == 1
    out = capsys.readouterr().out
    assert "✗ agents/calculator.py" in out and "agents/research_graph.py" not in out
