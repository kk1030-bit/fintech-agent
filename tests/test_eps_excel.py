"""W13-A: Excel download of the EPS nowcast of one published report version (after the experiment; not scored;
the report and its PDF are unchanged)."""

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


def test_one_version_reads_top_to_bottom_on_one_sheet_with_formulas_over_sourced_inputs():
    raw = build_workbook("2317", [_v("2317", 1, "2026-10-30T21:00:00+08:00")], datetime(2026, 12, 9, tzinfo=timezone.utc))
    wb = load_workbook(io.BytesIO(raw))
    assert wb.sheetnames == ["EPS 推估", "來源明細"] and wb.active.title == "EPS 推估"
    s = wb["EPS 推估"]
    assert s["A1"].value == "2317 鴻海　2026Q3 EPS 推估"
    assert "報告第 1 版" in s["A2"].value and "Agent v1" in s["A2"].value
    assert [s[c].value for c in ("A4", "B4", "C4", "D4")] == ["推估 EPS（元）", "低", "中", "高"]
    assert s["B6"].value == "2026-10-30 21:00" and s["B7"].value == "已推估"
    assert [s.cell(row=r, column=1).value for r in (12, 13, 14, 15)] == ["2026-07", "2026-08", "2026-09", "季營收合計"]
    assert sum(s.cell(row=r, column=2).value for r in (12, 13, 14)) == pytest.approx(30269.12)
    assert s["B15"].value == "=SUM(B12:B14)" and s["D19"].value == '=IF(B19=0,"",C19/B19)'
    assert [s.cell(row=r, column=4).value for r in (23, 24, 25)] == ["=MIN(D19:D22)", "=AVERAGE(D19:D22)", "=MAX(D19:D22)"]
    assert [s[c].value for c in ("B5", "C5", "D5")] == ["=B15*D23", "=B15*D24", "=B15*D25"]
    src = [r for r in wb["來源明細"].iter_rows(values_only=True) if r[0] == "第 1 版"]
    assert {r[2] for r in src if r[1].startswith("月營收")} == {"ev-fwd1-2317-rev-202609"}
    assert wb.calculation.fullCalcOnLoad


def test_several_versions_get_one_sheet_each():
    raw = build_workbook("2317", [_v("2317", 2, "2026-10-30T21:00:00+08:00"), _v("2317", 1, "2026-10-30T21:00:00+08:00")],
                         datetime(2026, 12, 9, tzinfo=timezone.utc))
    assert load_workbook(io.BytesIO(raw)).sheetnames == ["第 1 版", "第 2 版", "來源明細"]


def test_an_already_reported_quarter_gets_a_retro_estimate_when_the_data_allow():
    raw = build_workbook("2330", [_v("2330", 2, "2026-11-06T21:00:00+08:00")], datetime(2026, 12, 9, tzinfo=timezone.utc))
    s = load_workbook(io.BytesIO(raw))["EPS 推估"]
    assert s["A1"].value.endswith("2026Q3 EPS 回溯推估")
    assert s["B7"].value == "季報已公布・回溯推估" and s["B6"].value == "2026-10-15 15:21"
    assert "不和公布的 EPS 比較誤差" in s["A8"].value and s["B5"].value.startswith("=B")
    revs = [s.cell(row=r, column=2).value for r in range(12, 30) if s.cell(row=r, column=1).value == "季營收合計"]
    assert revs and revs[0].startswith("=SUM(")
    total = 0.0
    for r in range(12, 30):
        if s.cell(row=r, column=1).value == "季營收合計":
            break
        total += s.cell(row=r, column=2).value
    assert total == pytest.approx(14942.44)


def test_a_retro_estimate_without_all_three_months_stays_empty():
    raw = build_workbook("2454", [_v("2454", 1, "2026-11-13T21:00:00+08:00", ("researcher-v1.2.5", "reviewer-v1.2.2"))],
                         datetime(2026, 12, 9, tzinfo=timezone.utc))
    s = load_workbook(io.BytesIO(raw))["EPS 推估"]
    assert "Agent v2" in s["A2"].value and s["B7"].value == "季報已公布・回溯資料不足"
    assert s["B5"].value == "—" and "17.50" in s["A8"].value and "8 月、9 月" in s["A8"].value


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
    assert wb.sheetnames == ["EPS 推估", "來源明細"]  # version 2 and 2330 are not included
    assert "報告第 1 版" in wb["EPS 推估"]["A2"].value
    assert {row[0] for row in wb["來源明細"].iter_rows(values_only=True) if row[0] and row[0].startswith("第 ")} == {"第 1 版"}
    assert any(row[1] and "rv-2317-1" in row[1] for row in wb["來源明細"].iter_rows(values_only=True))


def test_route_refuses_fixtures_unknown_versions_and_reports_a_down_store(client, monkeypatch):
    from test_w12_store_down import DownStore

    monkeypatch.setattr(research_ui, "_reports", lambda: _Store([]))
    assert client.get("/api/ui/reports/rv-fixture-2454-0002/eps.xlsx").status_code == 404
    assert client.get("/api/ui/reports/rv-unknown/eps.xlsx").status_code == 404
    monkeypatch.setattr(research_ui, "_reports", lambda: DownStore())
    assert client.get("/api/ui/reports/rv-2317-2/eps.xlsx").status_code == 503  # store down: say so, not 404
