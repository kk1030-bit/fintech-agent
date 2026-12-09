"""W13-A: Excel download of the EPS nowcast for every published report version of a ticker (after the
experiment; not scored; the report and its PDF are unchanged)."""

from __future__ import annotations

import io
from datetime import datetime, timezone

import pytest
from openpyxl import load_workbook

import research_ui
from research_ui.eps_excel import agent_label, build_workbook


def _v(ticker, no, cutoff, prompts=("researcher-v1.2.2", "reviewer-v1.2.1")):
    return {"report_version_id": f"rv-{ticker}-{no}", "version_no": no, "status": "published",
            "published_at": "2026-11-09T06:54:00+00:00",
            "report": {"ticker": ticker, "cutoff_at": cutoff, "model_id": "gemini-3.5-flash-lite",
                       "prompt_versions": list(prompts)}}


def test_agent_label_follows_the_researcher_prompt_version():
    assert agent_label(["researcher-v1.2.2", "reviewer-v1.2.1"]) == "Agent v1"
    assert agent_label(["researcher-v1.2.5", "reviewer-v1.2.2"]) == "Agent v2"
    assert agent_label([]) == "—"


def test_workbook_has_one_row_per_report_version_with_formulas_over_sourced_inputs():
    raw = build_workbook("2317", [_v("2317", 2, "2026-10-30T21:00:00+08:00"), _v("2317", 1, "2026-10-30T21:00:00+08:00")],
                         datetime(2026, 12, 9, tzinfo=timezone.utc))
    wb = load_workbook(io.BytesIO(raw))
    assert wb.sheetnames == ["說明", "推估摘要", "月營收", "近四季"] and wb.active.title == "推估摘要"
    s = wb["推估摘要"]
    assert [s.cell(row=r, column=1).value for r in (4, 5)] == ["第 1 版", "第 2 版"]
    assert s["C4"].value == "Agent v1" and s["G4"].value == "已推估" and s["H4"].value == "2026Q3"
    assert s["I4"].value == "2026-10-30 21:00"
    assert s["J4"].value.startswith("=SUMIFS('月營收'!")
    assert s["K4"].value.startswith("=J4*_xlfn.MINIFS(") and s["L4"].value.startswith("=J4*AVERAGEIFS(")
    assert s["M4"].value.startswith("=J4*_xlfn.MAXIFS(")
    m = wb["月營收"]
    rows = [r for r in m.iter_rows(min_row=2, values_only=True) if r[0] == "第 1 版"]
    assert [r[1] for r in rows] == ["2026-07", "2026-08", "2026-09"]
    assert sum(r[2] for r in rows) == pytest.approx(30269.12)
    assert {r[3] for r in rows} == {"ev-fwd1-2317-rev-202609"}
    q = wb["近四季"]
    assert q["G2"].value == '=IF(C2=0,"",D2/C2)'
    assert wb.calculation.fullCalcOnLoad


def test_an_already_reported_quarter_gets_a_retro_estimate_when_the_data_allow():
    raw = build_workbook("2330", [_v("2330", 2, "2026-11-06T21:00:00+08:00")], datetime(2026, 12, 9, tzinfo=timezone.utc))
    wb = load_workbook(io.BytesIO(raw))
    s = wb["推估摘要"]
    assert s["G4"].value == "季報已公布・回溯推估" and s["I4"].value == "2026-10-15 15:21"
    assert s["K4"].value.startswith("=J4*_xlfn.MINIFS(") and "不和公布的 EPS 比較誤差" in s["N4"].value
    months = [r for r in wb["月營收"].iter_rows(min_row=2, values_only=True) if r[0]]
    assert sum(r[2] for r in months if isinstance(r[2], float)) == pytest.approx(14942.44)


def test_a_retro_estimate_without_all_three_months_stays_empty():
    raw = build_workbook("2454", [_v("2454", 1, "2026-11-13T21:00:00+08:00", ("researcher-v1.2.5", "reviewer-v1.2.2"))],
                         datetime(2026, 12, 9, tzinfo=timezone.utc))
    s = load_workbook(io.BytesIO(raw))["推估摘要"]
    assert s["C4"].value == "Agent v2" and s["G4"].value == "季報已公布・回溯資料不足"
    assert s["K4"].value is None and "17.50" in s["N4"].value and "8 月、9 月" in s["N4"].value


class _Store:
    def __init__(self, versions):
        self.versions = versions

    def published_versions(self):
        return self.versions

    def get(self, rv_id):
        raise KeyError(rv_id)


@pytest.fixture()
def client(tmp_path, clock):
    from test_research_ui import make_app

    return make_app(tmp_path, clock).test_client()


def test_route_downloads_only_the_chosen_version(client, monkeypatch):
    monkeypatch.setattr(research_ui, "_reports", lambda: _Store([
        _v("2317", 1, "2026-10-30T21:00:00+08:00"), _v("2317", 2, "2026-10-30T21:00:00+08:00"),
        _v("2330", 2, "2026-11-06T21:00:00+08:00")]))
    r = client.get("/api/ui/reports/rv-2317-1/eps.xlsx")
    assert r.status_code == 200
    assert r.headers["Content-Disposition"] == 'attachment; filename="2317-v1-rv-2317-1-eps.xlsx"'
    wb = load_workbook(io.BytesIO(r.data))
    s = wb["推估摘要"]
    assert s["B4"].value == "rv-2317-1" and s["A5"].value is None  # version 2 and 2330 are not included
    assert "報告第 1 版" in s["A1"].value
    assert {row[0] for row in wb["月營收"].iter_rows(min_row=2, values_only=True) if row[0] and row[0].startswith("第")} == {"第 1 版"}


def test_route_refuses_fixtures_unknown_versions_and_reports_a_down_store(client, monkeypatch):
    from test_w12_store_down import DownStore

    monkeypatch.setattr(research_ui, "_reports", lambda: _Store([]))
    assert client.get("/api/ui/reports/rv-fixture-2454-0002/eps.xlsx").status_code == 404
    assert client.get("/api/ui/reports/rv-unknown/eps.xlsx").status_code == 404
    monkeypatch.setattr(research_ui, "_reports", lambda: DownStore())
    assert client.get("/api/ui/reports/rv-2317-2/eps.xlsx").status_code == 503  # store down: say so, not 404
