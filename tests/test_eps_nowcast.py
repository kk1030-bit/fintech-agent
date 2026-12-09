"""W13-A: quarter EPS nowcast from monthly revenue (after the formal experiment; not scored, 0 LLM).

Reads the frozen forward snapshots only; never uses data that became public after the report's cutoff.
"""

from __future__ import annotations

import csv
import json

import pytest

import research_ui
from research_ui import eps_nowcast as en


def test_chinese_amounts_parse():
    assert en.parse_twd("3兆8,987億2,700萬元") / 1e8 == pytest.approx(38987.27)
    assert en.parse_twd("553億9仟9佰萬元") / 1e8 == pytest.approx(553.99)
    assert en.parse_twd("5,118億5,700萬元") / 1e8 == pytest.approx(5118.57)


def test_2317_at_its_report_cutoff_is_estimated_from_its_own_monthly_revenue():
    r = en.nowcast("2317", "2026-10-30T21:00:00+08:00")
    assert r["status"] == "estimated" and r["target_period"] == "2026Q3"
    assert r["revenue"] == pytest.approx(30269.12)
    assert r["estimate"] == {"low": 3.75, "base": 5.01, "high": 6.1}
    assert [x["month"] for x in r["revenue_inputs"]] == ["2026-07", "2026-08", "2026-09"]
    assert {x["evidence_id"] for x in r["revenue_inputs"]} == {"ev-fwd1-2317-rev-202609"}
    assert [q["period"] for q in r["ratio_quarters"]] == ["2025Q3", "2025Q4", "2026Q1", "2026Q2"]
    assert all(x["available_at"] <= "2026-10-30T21:00:00+08:00" for x in r["revenue_inputs"] + r["ratio_quarters"])


@pytest.mark.parametrize("ticker,cutoff,eps,ev", [
    ("2330", "2026-11-06T21:00:00+08:00", 29.43, "ev-fwd1-2330-call-2026q3"),
    ("2454", "2026-11-13T21:00:00+08:00", 17.50, "ev-fwd1-2454-call-2026q3"),
])
def test_a_quarter_already_reported_by_the_cutoff_is_not_estimated(ticker, cutoff, eps, ev):
    r = en.nowcast(ticker, cutoff)
    assert r["status"] == "already_reported" and "estimate" not in r
    assert r["reported"]["eps"] == eps and r["reported"]["eps_evidence_id"] == ev


def test_retro_nowcast_uses_only_what_was_public_before_the_quarter_was_reported():
    r = en.nowcast("2330", "2026-11-06T21:00:00+08:00")["retro"]
    assert r["as_of"] == "2026-10-15T15:21:37+08:00"  # one second before the Q3 earnings release
    assert r["status"] == "estimated" and r["estimate"] == {"low": 26.33, "base": 28.83, "high": 32.05}
    assert r["revenue"] == pytest.approx(14942.44)  # Jan–Sep cumulative (10/08) minus Q1, Q2
    assert all(x["available_at"] <= r["as_of"] for x in r["revenue_inputs"] + r["ratio_quarters"])


def test_retro_nowcast_says_which_months_are_missing():
    r = en.nowcast("2454", "2026-11-13T21:00:00+08:00")["retro"]
    assert r["status"] == "insufficient" and r["months_found"] == [8, 9]  # July is not in the snapshot


def test_chinese_numeral_monthly_release_is_read():
    rows = [{"id": "ev-x", "available_at": "2026-10-08T16:55:37+08:00",
             "text": "聯發科技一百一十五年九月份自結合併營收淨額為新台幣553億9仟9佰萬元，較前月合併營收淨額新台幣641億8仟3佰萬元減少13.69%。"}]
    found = en.monthly_revenue(rows, 2026)
    assert found[9]["value"] == pytest.approx(553.99) and found[8]["value"] == pytest.approx(641.83)


def test_a_cutoff_without_a_forward_snapshot_says_so():
    assert en.nowcast("2330", "2026-09-30T17:30:00+08:00")["status"] == "no_snapshot"


def _tiny_snapshot(tmp_path, monkeypatch, evidence):
    snap, ev = tmp_path / "snap", tmp_path / "ev"
    snap.mkdir(), ev.mkdir()
    quarters = [{"period": p, "available_at": a, "revenue": 100.0, "eps": e} for p, a, e in [
        ("2025Q3", "2025-11-10T18:00:00+08:00", 1.0), ("2025Q4", "2026-02-10T18:00:00+08:00", 1.2),
        ("2026Q1", "2026-05-10T18:00:00+08:00", 1.1), ("2026Q2", "2026-08-10T18:00:00+08:00", 1.3)]]
    (snap / "financial-snapshots-2026-10-30.json").write_text(json.dumps(
        {"financials": {"9999": {"company_name": "測試", "quarters": quarters}}}), encoding="utf-8")
    with (ev / "evidence-2026-10-30.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, ["evidence_version_id", "ticker", "available_at", "captured_at", "paragraph"])
        w.writeheader()
        for row in evidence:
            w.writerow({"ticker": "9999", "captured_at": "", **row})
    monkeypatch.setattr(en, "SNAP_DIR", snap)
    monkeypatch.setattr(en, "EVIDENCE_DIR", ev)


def test_missing_month_means_no_estimate(tmp_path, monkeypatch):
    _tiny_snapshot(tmp_path, monkeypatch, [
        {"evidence_version_id": "ev-9999-rev", "available_at": "2026-10-08T14:00:00+08:00",
         "paragraph": "115年9月 當月營收10,000,000；115年8月 當月營收10,000,000"}])
    r = en.nowcast("9999", "2026-10-30T21:00:00+08:00")
    assert r["status"] == "insufficient" and r["months_found"] == [8, 9]


def test_evidence_published_after_the_cutoff_is_never_used(tmp_path, monkeypatch):
    _tiny_snapshot(tmp_path, monkeypatch, [
        {"evidence_version_id": "ev-9999-rev", "available_at": "2026-10-08T14:00:00+08:00",
         "paragraph": "115年9月 當月營收10,000,000；115年8月 當月營收10,000,000；115年7月 當月營收10,000,000"},
        {"evidence_version_id": "ev-9999-call-2026q3", "available_at": "2026-11-01T14:00:00+08:00",
         "paragraph": "每股盈餘為新台幣9.99元"}])
    r = en.nowcast("9999", "2026-10-30T21:00:00+08:00")
    assert r["status"] == "estimated"  # the Q3 release came after the cutoff, so it does not count
    assert r["revenue"] == pytest.approx(300.0)
    assert r["estimate"] == {"low": 3.0, "base": 3.45, "high": 3.9}


class _Store:
    def __init__(self, versions):
        self.versions = versions

    def published_versions(self):
        return self.versions


def _v(ticker, no, cutoff):
    return {"report_version_id": f"rv-{ticker}-{no}", "version_no": no, "report": {"ticker": ticker, "cutoff_at": cutoff}}


@pytest.fixture()
def client(tmp_path, clock):
    from test_research_ui import make_app

    return make_app(tmp_path, clock).test_client()


def test_api_uses_each_tickers_latest_published_report(client, monkeypatch):
    monkeypatch.setattr(research_ui, "_reports", lambda: _Store([
        _v("2317", 1, "2026-09-30T17:30:00+08:00"), _v("2317", 2, "2026-10-30T21:00:00+08:00"),
        _v("2330", 2, "2026-11-06T21:00:00+08:00")]))
    body = client.get("/api/ui/eps-nowcast").get_json()
    assert body["ok"] and body["label"].startswith("實驗後新增")
    by = {x["ticker"]: x for x in body["items"]}
    assert by["2317"]["report_version_no"] == 2 and by["2317"]["status"] == "estimated"
    assert by["2330"]["status"] == "already_reported"


def test_api_says_the_store_is_down_instead_of_an_empty_panel(client, monkeypatch):
    from test_w12_store_down import DownStore

    monkeypatch.setattr(research_ui, "_reports", lambda: DownStore())
    r = client.get("/api/ui/eps-nowcast")
    assert r.status_code == 503 and r.get_json()["error"] == "report_store_unavailable"
