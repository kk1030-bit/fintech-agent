"""W13-A: Excel download of the quarter EPS nowcast of one published report version (at its own data cutoff),
with low / base / high. Inputs are typed in
as values (blue) with their evidence id and availability time; the ratios and the estimates are Excel formulas
(black), so the sheet recalculates if an input is edited. Added after the formal experiment: not scored, not in any
report or PDF, 0 LLM calls.
"""

from __future__ import annotations

import io
import re
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .eps_nowcast import CAVEATS, LABEL, nowcast

TPE = ZoneInfo("Asia/Taipei")
FONT = "Arial"
INPUT = Font(name=FONT, color="0000FF")
FORMULA = Font(name=FONT, color="000000")
LINK = Font(name=FONT, color="008000")
BOLD = Font(name=FONT, bold=True)
HEAD_FILL = PatternFill("solid", fgColor="EAF2FE")
THIN = Border(bottom=Side(style="thin", color="E6E4DD"))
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


def _header(ws, row: int, titles: list[str], widths: list[int]) -> None:
    for i, (t, w) in enumerate(zip(titles, widths), start=1):
        c = ws.cell(row=row, column=i, value=t)
        c.font, c.fill, c.alignment = BOLD, HEAD_FILL, Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = ws.cell(row=row + 1, column=1)


def build_workbook(ticker: str, versions: list[dict[str, Any]], generated_at: datetime) -> bytes:
    """``versions``: the ticker's published report versions (store rows with ``report``), any order."""
    versions = sorted(versions, key=lambda v: v["version_no"])
    results = [(v, nowcast(ticker, v["report"]["cutoff_at"], v["report_version_id"])) for v in versions]
    company = next((r.get("company") for _, r in results if r.get("company")), "")

    wb = Workbook()
    info = wb.active
    info.title = "說明"
    summary = wb.create_sheet("推估摘要")
    months = wb.create_sheet("月營收")
    quarters = wb.create_sheet("近四季")

    # ---- inputs: monthly revenue (values) ----
    _header(months, 1, ["報告版本", "月份", "營收（億元）", "來源證據 ID", "可得時間（台北）", "原文摘錄"],
            [12, 22, 16, 30, 20, 60])
    mrow = 2
    # ---- inputs: last four quarters (values) + ratio (formula) ----
    _header(quarters, 1, ["報告版本", "財報期", "營收（億元）", "EPS（元）", "EPS 來源", "可得時間（台北）", "EPS／營收"],
            [12, 12, 16, 12, 18, 20, 14])
    qrow = 2
    for v, r in results:
        key = f"第 {v['version_no']} 版"
        r = _block(r)
        if r is None:
            continue
        for x in r["revenue_inputs"]:
            sign = -1 if str(x["month"]).startswith("減 ") else 1  # cumulative-minus-quarters path (2330 style)
            months.cell(row=mrow, column=1, value=key).font = FORMULA
            months.cell(row=mrow, column=2, value=x["month"]).font = FORMULA
            c = months.cell(row=mrow, column=3, value=sign * round(x["value"], 2))
            c.font, c.number_format = INPUT, "#,##0.00;(#,##0.00);-"
            months.cell(row=mrow, column=4, value=x["evidence_id"]).font = FORMULA
            months.cell(row=mrow, column=5, value=_local(x["available_at"])).font = FORMULA
            months.cell(row=mrow, column=6, value=x.get("quote") or "").font = FORMULA
            mrow += 1
        for q in r["ratio_quarters"]:
            quarters.cell(row=qrow, column=1, value=key).font = FORMULA
            quarters.cell(row=qrow, column=2, value=q["period"]).font = FORMULA
            c = quarters.cell(row=qrow, column=3, value=q["revenue"])
            c.font, c.number_format = INPUT, "#,##0.00"
            c = quarters.cell(row=qrow, column=4, value=q["eps"])
            c.font, c.number_format = INPUT, "0.00"
            src = {"mops_direct": "MOPS", "finmind_quarterly": "FinMind（推算）"}.get(q.get("eps_source"), q.get("eps_source") or "")
            quarters.cell(row=qrow, column=5, value=src).font = FORMULA
            quarters.cell(row=qrow, column=6, value=_local(q["available_at"])).font = FORMULA
            c = quarters.cell(row=qrow, column=7, value=f"=IF(C{qrow}=0,\"\",D{qrow}/C{qrow})")
            c.font, c.number_format = FORMULA, "0.000000"
            qrow += 1
    m_last, q_last = max(mrow - 1, 2), max(qrow - 1, 2)
    months.cell(row=mrow + 1, column=1, value="藍字為輸入值（取自凍結快照的證據段落）；來源證據 ID 對應網站來源抽屜與 data/manual/forward/。").font = Font(name=FONT, italic=True, color="6B6A60")
    quarters.cell(row=qrow + 1, column=1, value="藍字為輸入值（財報快照 data/forward/）；EPS／營收 為公式。").font = Font(name=FONT, italic=True, color="6B6A60")

    # ---- summary: one row per report version; estimates are formulas over the input sheets ----
    titles = ["報告版本", "報告版本 ID", "Agent 版本", "模型／prompt", "資料截止（台北）", "發布時間（台北）", "狀態",
              "推估對象", "推估基準時間（台北）", "季營收（億元）", "低（元）", "中（元）", "高（元）", "說明"]
    _header(summary, 3, titles, [10, 40, 11, 36, 18, 18, 22, 10, 20, 14, 10, 10, 10, 64])
    summary["A1"] = f"{ticker} {company}　報告第 {versions[0]['version_no']} 版的當季 EPS 推估（{LABEL}）" if len(versions) == 1 else f"{ticker} {company}　當季 EPS 推估（{LABEL}）"
    summary["A1"].font = Font(name=FONT, bold=True, size=13)
    summary["A2"] = "EPS ≈ 季營收 × 近四季「EPS／營收」的最低、平均、最高。季營收與比率見「月營收」「近四季」兩頁；本頁數字為公式。"
    summary["A2"].font = Font(name=FONT, color="6B6A60")
    row = 4
    for v, r in results:
        rep = v["report"]
        key = f"第 {v['version_no']} 版"
        est = _block(r)
        base_time = (r.get("retro") or {}).get("as_of") if r["status"] == "already_reported" else rep["cutoff_at"]
        vals = [key, v["report_version_id"], agent_label(rep.get("prompt_versions")),
                f"{rep.get('model_id') or '—'}・{', '.join(rep.get('prompt_versions') or []) or '—'}",
                _local(rep["cutoff_at"]), _local(v.get("published_at")), _status(r),
                r.get("target_period") or "", _local(base_time) if (est or r["status"] == "already_reported") else ""]
        for i, val in enumerate(vals, start=1):
            summary.cell(row=row, column=i, value=val).font = FORMULA
        if est:
            rev = f"SUMIFS('月營收'!$C$2:$C${m_last},'月營收'!$A$2:$A${m_last},$A{row})"
            rng = f"'近四季'!$G$2:$G${q_last},'近四季'!$A$2:$A${q_last},$A{row}"
            for col, f in ((10, f"={rev}"), (11, f"=J{row}*_xlfn.MINIFS({rng})"), (12, f"=J{row}*AVERAGEIFS({rng})"),
                           (13, f"=J{row}*_xlfn.MAXIFS({rng})")):
                c = summary.cell(row=row, column=col, value=f)
                c.font, c.number_format = (LINK if col == 10 else FORMULA), ("#,##0.00" if col == 10 else "0.00")
        note = ""
        if r["status"] == "estimated":
            note = "只用資料截止前已公布的月營收與季報；不是正式評估、不是投資建議。"
        elif r["status"] == "already_reported":
            rep_info = r["reported"]
            note = f"{r.get('target_period')} 季報在資料截止前已公布：{_local(rep_info['available_at'])}（{rep_info['evidence_id']}）"
            if rep_info.get("eps") is not None:
                note += f"，公布的 EPS {rep_info['eps']:.2f} 元（{rep_info['eps_evidence_id']}）"
            note += "。"
            note += ("回溯推估只用季報公布前已公布的資料，不和公布的 EPS 比較誤差。" if est
                     else f"回溯推估：{(r.get('retro') or {}).get('message', '無法推估。')}")
        else:
            note = r.get("message") or ""
        c = summary.cell(row=row, column=14, value=note)
        c.font, c.alignment = FORMULA, Alignment(wrap_text=True, vertical="top")
        for col in range(1, 15):
            summary.cell(row=row, column=col).border = THIN
        row += 1
    if any(_block(r) for _, r in results):
        summary["K3"].comment = Comment("以近四季「EPS／營收」的最低值計算（情境範圍，不是信賴區間）。", "fintech-agent")
    summary.freeze_panes = "C4"

    # ---- notes ----
    info["A1"] = f"{ticker} {company}　當季 EPS 推估"
    info["A1"].font = Font(name=FONT, bold=True, size=14)
    lines = [
        f"標示：{LABEL}",
        f"產生時間（台北）：{generated_at.astimezone(TPE):%Y-%m-%d %H:%M}",
        ("範圍：" + "、".join(f"報告第 {v['version_no']} 版（{v['report_version_id']}）" for v in versions)
         + "，用該版本自己的資料截止時間推估。"),
        "方法：推估對象＝資料截止前已有財報的最後一季的下一季。三個月營收不齊就不推估。",
        "　　　該季財報在資料截止前已公布的，改做「回溯推估」：同一套公式，只用財報公布前一秒已公布的資料（推估基準時間欄）；不和公布的 EPS 比較誤差。",
        "　　　EPS ≈ 季營收 × 近四季「EPS／營收」的最低（低）、平均（中）、最高（高）。用每季自己的 EPS，所以不需要股數。",
        "來源：data/forward/financial-snapshots-YYYY-MM-DD.json（季報）、data/manual/forward/evidence-YYYY-MM-DD.csv（月營收與公告），與報告同一批凍結快照。",
        "格式：藍字＝輸入值，黑字＝公式，綠字＝跨頁引用。修改輸入值後，摘要會重新計算。",
        "",
        "限制：",
        *[f"・{c}" for c in CAVEATS],
        "・這份 Excel 不是已發布報告的一部分；報告與 PDF 的內容和 hash 都沒有改變。",
    ]
    for i, text in enumerate(lines, start=3):
        info.cell(row=i, column=1, value=text).font = Font(name=FONT)
    info.column_dimensions["A"].width = 120
    wb.active = 1  # open on the summary
    for ws in (info, summary, months, quarters):
        for r_ in ws.iter_rows():
            for c in r_:
                if c.font is None or c.font.name != FONT:
                    c.font = Font(name=FONT, bold=c.font.bold if c.font else False, color=c.font.color if c.font else None)
    wb.calculation.fullCalcOnLoad = True
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
