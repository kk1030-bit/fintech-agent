"""W13-A: Excel download of the quarter EPS nowcast of one published report version (at its own data cutoff),
with low / base / high, laid out on one sheet read top to bottom (result, quarter revenue, four-quarter ratios,
notes). Inputs are values (blue) and the ratios and estimates are Excel formulas (black), so the sheet
recalculates if an input is edited; the evidence behind every input is on 來源明細. Added after the formal experiment: not scored, not in any
report or PDF, 0 LLM calls.
"""

from __future__ import annotations

import io
import re
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from .eps_nowcast import CAVEATS, LABEL, nowcast

TPE = ZoneInfo("Asia/Taipei")
FONT = "Arial"
INPUT = Font(name=FONT, size=11, color="0000FF")
FORMULA = Font(name=FONT, size=11, color="000000")
NORMAL = Font(name=FONT, size=11)
MUTED = Font(name=FONT, size=11, color="6B6A60")
BOLD = Font(name=FONT, size=11, bold=True)
TITLE = Font(name=FONT, size=15, bold=True)
SECTION = Font(name=FONT, size=12, bold=True, color="2563EB")
BIG = Font(name=FONT, size=16, bold=True)
HEAD_FILL = PatternFill("solid", fgColor="EAF2FE")
LINE = Border(bottom=Side(style="thin", color="C9C6BC"))
TOP = Border(top=Side(style="thin", color="C9C6BC"))
RIGHT = Alignment(horizontal="right")
RATIO = "0.000000"
STATUS = {"estimated": "已推估", "already_reported": "季報已公布・不推估", "insufficient": "資料不足・不推估",
          "no_snapshot": "無對應快照・不推估"}


def agent_label(prompt_versions: list[str] | None) -> str:
    """Agent v1 = researcher-v1.2.2; Agent v2 = researcher-v1.2.3 and later (handoff/agent-version-changes.md)."""
    for p in prompt_versions or []:
        m = re.fullmatch(r"researcher-v1\.2\.(\d+)", p.strip())
        if m:
            return "Agent v1" if int(m.group(1)) <= 2 else "Agent v2"
    return "—"


def _local(iso: str | None) -> str:
    return datetime.fromisoformat(iso).astimezone(TPE).strftime("%Y-%m-%d %H:%M") if iso else ""


def _block(r: dict[str, Any]) -> dict[str, Any] | None:
    """The estimate shown for a version: the nowcast at its cutoff, or the retro nowcast when the quarter had
    already been reported by the cutoff."""
    if r["status"] == "estimated":
        return r
    retro = r.get("retro") or {}
    return retro if retro.get("status") == "estimated" else None


def _status(r: dict[str, Any]) -> str:
    if r["status"] == "already_reported":
        return "季報已公布・回溯推估" if _block(r) else "季報已公布・回溯資料不足"
    return STATUS.get(r["status"], r["status"])


def _style(c, font=None, fmt=None, fill=None, align=None, border=None):
    if font is not None:
        c.font = font
    if fmt:
        c.number_format = fmt
    if fill is not None:
        c.fill = fill
    if align is not None:
        c.alignment = align
    if border is not None:
        c.border = border
    return c


def _head_row(ws, row: int, titles: list[str]) -> None:
    for i, t in enumerate(titles, start=1):
        _style(ws.cell(row=row, column=i, value=t), BOLD, fill=HEAD_FILL, border=LINE)


def _fit_width(ws) -> None:
    """Print on A4 portrait, one page wide."""
    ws.page_setup.orientation, ws.page_setup.paperSize = "portrait", ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0


def _section(ws, row: int, text: str) -> None:
    _style(ws.cell(row=row, column=1, value=text), SECTION)


def _version_sheet(ws, ticker: str, company: str, v: dict[str, Any], r: dict[str, Any]) -> list[tuple]:
    """One report version on one sheet, read top to bottom: result, the quarter revenue, the four-quarter ratios,
    notes. Returns the source rows for the 來源明細 sheet."""
    rep = v["report"]
    est = _block(r)
    retro = r["status"] == "already_reported"
    target = r.get("target_period") or ""
    for col, w in zip("ABCDE", (24, 18, 18, 18, 26)):
        ws.column_dimensions[col].width = w
    ws.sheet_view.showGridLines = False

    _style(ws["A1"], TITLE).value = f"{ticker} {company}　{target} EPS {'回溯推估' if retro else '推估'}".strip()
    _style(ws["A2"], MUTED).value = (f"報告第 {v['version_no']} 版・資料截止 {_local(rep['cutoff_at'])}・"
                                     f"{agent_label(rep.get('prompt_versions'))}・{LABEL}")

    # ---- result ----
    _head_row(ws, 4, ["推估 EPS（元）", "低", "中", "高"])
    _style(ws["A5"], BOLD).value = target or "—"
    _style(ws["A6"], MUTED).value = "推估基準時間"
    base_time = (r.get("retro") or {}).get("as_of") if retro else rep["cutoff_at"]
    _style(ws["B6"], MUTED).value = _local(base_time) if (est or retro) else "—"
    _style(ws["A7"], MUTED).value = "狀態"
    _style(ws["B7"], MUTED).value = _status(r)
    note = ""
    if retro:
        ri = r["reported"]
        note = f"這一季的季報在資料截止前已公布（{_local(ri['available_at'])}"
        if ri.get("eps") is not None:
            note += f"，EPS {ri['eps']:.2f} 元"
        note += "）。"
        note += ("下面是只用季報公布前已公布的資料所做的回溯推估，不和公布的 EPS 比較誤差。" if est
                 else f"回溯推估：{(r.get('retro') or {}).get('message', '無法推估。')}")
    elif not est:
        note = r.get("message") or ""
    if note:
        ws.merge_cells("A8:E8")
        _style(ws["A8"], NORMAL, align=Alignment(wrap_text=True, vertical="top")).value = note
        ws.row_dimensions[8].height = 16 * -(-len(note) // 46) + 2
    sources: list[tuple] = []
    if not est:
        for col in "BCD":
            _style(ws[f"{col}5"], BIG, align=RIGHT).value = "—"
        row = 10
    else:
        # ---- ① quarter revenue ----
        row = 10
        _section(ws, row, "① 季營收")
        _head_row(ws, row + 1, ["月份", "營收（億元）", "公布時間", "", "來源證據 ID"])
        first = row + 2
        row = first
        for x in est["revenue_inputs"]:
            sign = -1 if str(x["month"]).startswith("減 ") else 1  # cumulative-minus-quarters path (2330 style)
            _style(ws.cell(row=row, column=1, value=x["month"]), NORMAL)
            _style(ws.cell(row=row, column=2, value=sign * round(x["value"], 2)), INPUT, "#,##0.00;(#,##0.00)")
            _style(ws.cell(row=row, column=3, value=_local(x["available_at"])), MUTED)
            _style(ws.cell(row=row, column=5, value=x["evidence_id"]), MUTED)
            sources.append((f"月營收 {x['month']}", x["evidence_id"], _local(x["available_at"]), x.get("quote") or ""))
            row += 1
        rev_cell = f"B{row}"
        _style(ws.cell(row=row, column=1, value="季營收合計"), BOLD, border=TOP)
        _style(ws.cell(row=row, column=2, value=f"=SUM(B{first}:B{row - 1})"), Font(name=FONT, bold=True), "#,##0.00", border=TOP)
        for col in (3, 4, 5):
            ws.cell(row=row, column=col).border = TOP

        # ---- ② four quarters ----
        row += 2
        _section(ws, row, "② 近四季 EPS／營收")
        _head_row(ws, row + 1, ["財報期", "營收（億元）", "EPS（元）", "EPS／營收", "公布時間"])
        qfirst = row + 2
        row = qfirst
        for q in est["ratio_quarters"]:
            _style(ws.cell(row=row, column=1, value=q["period"]), NORMAL)
            _style(ws.cell(row=row, column=2, value=q["revenue"]), INPUT, "#,##0.00")
            _style(ws.cell(row=row, column=3, value=q["eps"]), INPUT, "0.00")
            _style(ws.cell(row=row, column=4, value=f'=IF(B{row}=0,"",C{row}/B{row})'), FORMULA, RATIO)
            _style(ws.cell(row=row, column=5, value=_local(q["available_at"])), MUTED)
            src = {"mops_direct": "MOPS", "finmind_quarterly": "FinMind（推算）"}.get(q.get("eps_source"), q.get("eps_source") or "")
            sources.append((f"季報 {q['period']}", src, _local(q["available_at"]), f"營收 {q['revenue']:,.2f} 億元、EPS {q['eps']:.2f} 元"))
            row += 1
        qlast = row - 1
        ratio = {}
        for label, fn in (("最低", "MIN"), ("平均", "AVERAGE"), ("最高", "MAX")):
            _style(ws.cell(row=row, column=3, value=label), MUTED, align=RIGHT, border=TOP if label == "最低" else None)
            _style(ws.cell(row=row, column=4, value=f"={fn}(D{qfirst}:D{qlast})"), FORMULA, RATIO, border=TOP if label == "最低" else None)
            ratio[label] = f"D{row}"
            row += 1
        for col, key in (("B", "最低"), ("C", "平均"), ("D", "最高")):
            _style(ws[f"{col}5"], BIG, "0.00", align=RIGHT).value = f"={rev_cell}*{ratio[key]}"

    # ---- ③ notes ----
    row += 1
    _section(ws, row, "說明")
    lines = ["EPS ≈ 季營收 × 近四季「EPS／營收」的最低（低）、平均（中）、最高（高）；用每季自己的 EPS，不需要股數。",
             "藍字＝輸入值（取自與報告同一批的凍結快照），黑字＝公式；改輸入值會重新計算。", *CAVEATS]
    for text in lines:
        row += 1
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=5)
        _style(ws.cell(row=row, column=1, value=f"・{text}"), MUTED, align=Alignment(wrap_text=True, vertical="top"))
        ws.row_dimensions[row].height = 16 * -(-len(text) // 46)
    ws.freeze_panes = "A4"
    _fit_width(ws)
    return sources


def build_workbook(ticker: str, versions: list[dict[str, Any]], generated_at: datetime) -> bytes:
    """``versions``: published report versions (store rows with ``report``); the route passes only the one being
    viewed. Each version gets one sheet; a 來源明細 sheet lists the evidence behind every input."""
    versions = sorted(versions, key=lambda v: v["version_no"])
    results = [(v, nowcast(ticker, v["report"]["cutoff_at"], v["report_version_id"])) for v in versions]
    company = next((r.get("company") for _, r in results if r.get("company")), "")

    wb = Workbook()
    wb.remove(wb.active)
    src_rows: list[tuple] = []
    for v, r in results:
        ws = wb.create_sheet("EPS 推估" if len(results) == 1 else f"第 {v['version_no']} 版")
        rows = _version_sheet(ws, ticker, company, v, r)
        src_rows += [(f"第 {v['version_no']} 版", *x) for x in rows]

    src = wb.create_sheet("來源明細")
    for col, w in zip("ABCDE", (10, 22, 28, 18, 70)):
        src.column_dimensions[col].width = w
    _style(src["A1"], TITLE).value = f"{ticker} {company}　推估用到的資料"
    info = [("產生時間", f"{generated_at.astimezone(TPE):%Y-%m-%d %H:%M}（台北）")]
    for v in versions:
        rep = v["report"]
        info += [(f"第 {v['version_no']} 版", f"{v['report_version_id']}・發布 {_local(v.get('published_at'))}・"
                  f"{rep.get('model_id') or '—'}・{', '.join(rep.get('prompt_versions') or []) or '—'}")]
    info += [("資料來源", "data/forward/financial-snapshots-YYYY-MM-DD.json（季報）、data/manual/forward/evidence-YYYY-MM-DD.csv（月營收、公告）")]
    row = 2
    for k, val in info:
        _style(src.cell(row=row, column=1, value=k), MUTED)
        src.merge_cells(start_row=row, start_column=2, end_row=row, end_column=5)
        _style(src.cell(row=row, column=2, value=val), NORMAL)
        row += 1
    row += 1
    _head_row(src, row, ["報告版本", "項目", "來源", "公布時間", "原文摘錄"])
    src.freeze_panes = src.cell(row=row + 1, column=1)
    for x in src_rows:
        row += 1
        for i, val in enumerate(x, start=1):
            _style(src.cell(row=row, column=i, value=val), NORMAL,
                   align=Alignment(wrap_text=True, vertical="top") if i == 5 else None)
    src.sheet_view.showGridLines = False
    _fit_width(src)

    wb.active = 0
    wb.calculation.fullCalcOnLoad = True
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
