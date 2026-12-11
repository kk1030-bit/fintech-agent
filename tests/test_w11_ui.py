"""W11-A display fixes (UI only; report content, PDFs and the locked files untouched)."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "static" / "research.js").read_text(encoding="utf-8")
CSS = (ROOT / "static" / "research.css").read_text(encoding="utf-8")


def test_fixture_rows_say_in_words_that_they_are_test_data():
    assert "不是 Agent 的研究結果" in JS
    assert JS.count("${FIXTURE_NOTE}") == 1  # report detail
    assert 'r.synthetic_fixture ? "測試資料"' in JS  # the published-reports dropdown (RC2) says it in words too


def test_long_unbroken_text_wraps_in_report_lists_and_drawer():
    assert "#reportSection li" in CSS and "#drawerBody dd" in CSS and "overflow-wrap: anywhere" in CSS


def test_source_url_note_says_the_snapshot_paragraph_is_what_counts():
    assert "原始網址可能已移動或失效，內容一律以這裡保存的段落與 hash 為準" in JS


def test_unresolved_fragment_reason_no_longer_mentions_obs():
    src = (ROOT / "research_ui" / "report_data.py").read_text(encoding="utf-8")
    assert "例如工具觀察編號 obs-*" not in src and "快照中找不到這個片段，或它在資料截止之後才可得" in src


def test_draft_unknowns_stored_as_objects_show_their_text():
    # RC2.1: replay CASE-19 (11/14) stores unknowns as {description, unknown_id}; the page showed "[object Object]"
    assert "d.unknowns.map(unknownText)" in JS
    assert "x.description || x.text || x.summary" in JS


def test_phone_buttons_stay_40px_after_the_rc2_styles():
    css = (ROOT / "static" / "research.css").read_text(encoding="utf-8")
    assert css.rstrip().endswith("@media (max-width: 640px) { .btn-link { min-height: 40px; } }")



def test_codes_inside_recorded_review_text_read_in_chinese_on_screen():
    # RC2.1 (12/11): rule/model wording stays in the records; the page swaps tool and field codes for Chinese names
    assert "function plainCodes(text)" in JS
    assert "esc(plainCodes(i.reason))" in JS and "esc(plainCodes(i.required_evidence)" in JS
    assert 'unknowns: "未知事項"' in JS and 'eps_ttm: "近四季 EPS"' in JS
    assert "紀錄檔本身不變" in JS
