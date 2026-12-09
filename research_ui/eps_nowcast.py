"""W13-A: quarter EPS nowcast from monthly revenue (added after the formal experiment; not scored, not part of any
published report or PDF, 0 LLM calls).

For a published report with data cutoff T:
  * the target quarter is the one after the latest quarter whose financial statements were available by T;
  * if that quarter's own report / earnings release was already public by T, there is nothing to estimate
    (status ``already_reported``);
  * otherwise the quarter's three monthly revenues must all have been public by T (else ``insufficient``);
  * estimate = quarter revenue x (EPS / revenue) of each of the last four quarters; low / base / high are the
    min / mean / max of those four ratios. Using each quarter's own EPS avoids a share count and the
    parent-vs-consolidated split, assuming the share count did not change much.

Inputs are read, never written, from the frozen forward snapshots in ``data/forward/`` (financial statements) and
``data/manual/forward/`` (evidence paragraphs), the same files the reports were built from. Only the paragraphs'
own numbers are used, each with its evidence id and availability time.
"""

from __future__ import annotations

import csv
import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from statistics import mean
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SNAP_DIR = ROOT / "data" / "forward"
EVIDENCE_DIR = ROOT / "data" / "manual" / "forward"

LABEL = "實驗後新增・未納入正式評估・0 次 LLM"
CAVEATS = [
    "只在「這一季三個月營收都已公布、季報還沒公布」的期間有意義；季報公布後就不需要推估。",
    "月營收是公司自結數，與董事會通過的季報營收可能略有差異。",
    "推估只假設獲利率（每 1 億營收的 EPS）落在近四季的範圍內；業外收支或一次性損益會讓實際值偏離，"
    "低／中／高是情境範圍，不是信賴區間。",
    "這不是估值，也不是投資建議；沒有放進已發布報告或 PDF，也沒有納入正式實驗與評分。",
    "季報在資料截止前已公布的，改列「回溯推估」：同一套公式，只用該季財報公布前一秒已公布的資料；不和公布的 EPS 比較誤差。",
]

_UNITS = {"兆": 10**12, "億": 10**8, "萬": 10**4}
_SMALL = {"仟": 1000, "千": 1000, "佰": 100, "百": 100, "拾": 10, "十": 10}


def _ts(s: str | None) -> datetime | None:
    return datetime.fromisoformat(s) if s else None


def parse_twd(text: str) -> float:
    """'3兆8,987億2,700萬元' / '553億9仟9佰萬元' / '5,118億5,700萬元' -> NT dollars."""
    text = text.replace(",", "").rstrip("元")
    total = 0.0
    for unit, scale in _UNITS.items():
        if unit in text:
            head, text = text.split(unit, 1)
            total += _small(head) * scale
    if text:
        total += _small(text)
    return total


def _small(s: str) -> float:
    if not s:
        return 0.0
    if re.fullmatch(r"\d+(\.\d+)?", s):
        return float(s)
    val, num = 0.0, ""
    for ch in s:
        if ch.isdigit() or ch == ".":
            num += ch
        elif ch in _SMALL:
            val += float(num or 1) * _SMALL[ch]
            num = ""
        else:
            raise ValueError(f"unexpected amount text: {s!r}")
    return val + (float(num) if num else 0.0)


def _quarter_months(period: str) -> tuple[int, list[int]]:
    year, q = int(period[:4]), int(period[-1])
    return year, [3 * q - 2, 3 * q - 1, 3 * q]


def _next_period(period: str) -> str:
    year, q = int(period[:4]), int(period[-1])
    return f"{year + 1}Q1" if q == 4 else f"{year}Q{q + 1}"


def _snapshot_for(cutoff_at: str) -> tuple[Path, Path] | None:
    day = _ts(cutoff_at).date().isoformat()
    snap, ev = SNAP_DIR / f"financial-snapshots-{day}.json", EVIDENCE_DIR / f"evidence-{day}.csv"
    return (snap, ev) if snap.exists() and ev.exists() else None


def _evidence(path: Path, ticker: str, as_of: datetime) -> list[dict[str, Any]]:
    rows = []
    with path.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            avail = row.get("available_at") or row.get("captured_at")
            if row.get("ticker") != ticker or not avail or _ts(avail) > as_of:
                continue
            rows.append({"id": row["evidence_version_id"], "available_at": avail, "text": row.get("paragraph") or ""})
    return rows


def monthly_revenue(rows: list[dict[str, Any]], year: int) -> dict[int, dict[str, Any]]:
    """Single-month revenues (億元) found in the evidence paragraphs, newest evidence first."""
    found: dict[int, dict[str, Any]] = {}
    roc = year - 1911
    for ev in sorted(rows, key=lambda r: r["available_at"], reverse=True):
        t = ev["text"]
        # MOPS monthly table, 仟元: "115年9月 當月營收1,158,633,235"
        for m, v in re.findall(rf"{roc}年(\d{{1,2}})月 當月營收([\d,]+)", t):
            found.setdefault(int(m), {"value": int(v.replace(",", "")) / 1e5, "evidence_id": ev["id"],
                                      "available_at": ev["available_at"], "quote": f"{roc}年{m}月 當月營收{v}"})
        # press release: "2026年9月合併營收約為新台幣5,118億5,700萬元"
        for m, amt in re.findall(rf"{year}年(\d{{1,2}})月合併營收約為新台幣([\d,兆億萬仟佰]+元)", t):
            found.setdefault(int(m), {"value": parse_twd(amt) / 1e8, "evidence_id": ev["id"],
                                      "available_at": ev["available_at"], "quote": f"{year}年{m}月合併營收約為新台幣{amt}"})
        # "一百一十五年九月份自結合併營收淨額為新台幣553億9仟9佰萬元，較前月合併營收淨額新台幣641億8仟3佰萬元"
        for yr, mo, amt, prev in re.findall(r"([一二三四五六七八九十百]+)年([一二三四五六七八九十]+)月份自結合併營收淨額為新台幣"
                                            r"([\d,兆億萬仟佰]+元)(?:，較前月合併營收淨額新台幣([\d,兆億萬仟佰]+元))?", t):
            if _cn_int(yr) != roc:
                continue
            m = _cn_int(mo)
            found.setdefault(m, {"value": parse_twd(amt) / 1e8, "evidence_id": ev["id"], "available_at": ev["available_at"],
                                 "quote": f"{yr}年{mo}月份自結合併營收淨額為新台幣{amt}"})
            if prev and m > 1:
                found.setdefault(m - 1, {"value": parse_twd(prev) / 1e8, "evidence_id": ev["id"],
                                         "available_at": ev["available_at"], "quote": f"較前月合併營收淨額新台幣{prev}"})
    return found


_CN = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}


def _cn_int(s: str) -> int:
    """一百一十五 -> 115, 十二 -> 12, 九 -> 9."""
    total, num = 0, 0
    for ch in s:
        if ch in _CN:
            num = _CN[ch]
        elif ch == "十":
            total += (num or 1) * 10
            num = 0
        elif ch == "百":
            total += (num or 1) * 100
            num = 0
    return total + num


def _cumulative(rows: list[dict[str, Any]], year: int, month: int) -> dict[str, Any] | None:
    """'累計2026年1至9月營收約為新台幣3兆8,987億2,700萬元' (億元)."""
    for ev in sorted(rows, key=lambda r: r["available_at"], reverse=True):
        hit = re.search(rf"累計{year}年1至{month}月營收約為新台幣([\d,兆億萬仟佰]+元)", ev["text"])
        if hit:
            return {"value": parse_twd(hit.group(1)) / 1e8, "evidence_id": ev["id"], "available_at": ev["available_at"],
                    "quote": hit.group(0)}
    return None


def _already_reported(rows: list[dict[str, Any]], ticker: str, period: str) -> dict[str, Any] | None:
    key = period.lower()
    hits = [ev for ev in sorted(rows, key=lambda r: r["available_at"]) if re.search(rf"-{ticker}-(call|fs)-{key}$", ev["id"])]
    if not hits:
        return None
    out = {"evidence_id": hits[0]["id"], "available_at": hits[0]["available_at"], "eps": None, "eps_evidence_id": None}
    for ev in hits:  # the earnings release states the quarter's EPS; the MOPS filing only has the year-to-date figure
        eps = re.search(r"每股盈餘為新台幣([\d.]+)元", ev["text"])
        if eps:
            out.update(eps=float(eps.group(1)), eps_evidence_id=ev["id"])
            break
    return out


def _estimate(fin: dict[str, Any], rows: list[dict[str, Any]], ticker: str, as_of: datetime,
              target: str | None = None) -> dict[str, Any]:
    """The method itself, using only what was public by ``as_of``."""
    quarters = sorted((q for q in fin["quarters"] if q.get("available_at") and _ts(q["available_at"]) <= as_of),
                      key=lambda q: q["period"])
    if not quarters:
        return {"status": "insufficient", "message": "資料截止前沒有可用的季報。"}
    target = target or _next_period(quarters[-1]["period"])
    out: dict[str, Any] = {"target_period": target}
    rows = [r for r in rows if _ts(r["available_at"]) <= as_of]
    year, months = _quarter_months(target)
    found = monthly_revenue(rows, year)
    inputs = [found[m] | {"month": f"{year}-{m:02d}"} for m in months if m in found]
    revenue = None
    if len(inputs) == 3:
        revenue = sum(x["value"] for x in inputs)
    else:
        cum = _cumulative(rows, year, months[-1])
        prior = [q for q in quarters if q["period"].startswith(str(year)) and q["period"] < target]
        if cum and len(prior) == int(target[-1]) - 1:
            revenue = cum["value"] - sum(q["revenue"] for q in prior)
            inputs = [cum | {"month": f"{year}-01～{months[-1]:02d} 累計"}] + [
                {"month": f"減 {q['period']} 季報營收", "value": q["revenue"], "evidence_id": "財報快照",
                 "available_at": q["available_at"], "quote": None} for q in prior]
    if revenue is None:
        have = sorted(int(x["month"][-2:]) for x in inputs)
        return {**out, "status": "insufficient", "months_found": have,
                "message": f"{target} 的三個月營收沒有全部公布（快照裡只有 "
                           f"{'、'.join(f'{m} 月' for m in have) or '0 個月'}），無法推估。"}
    last4 = [q for q in quarters if q.get("eps") is not None and q.get("revenue")][-4:]
    if len(last4) < 4:
        return {**out, "status": "insufficient", "message": "不足四季的 EPS 與營收。"}
    ratios = [q["eps"] / q["revenue"] for q in last4]
    lo, base, hi = (round(revenue * r, 2) for r in (min(ratios), mean(ratios), max(ratios)))
    return {**out, "status": "estimated", "revenue": round(revenue, 2), "revenue_inputs": inputs,
            "ratio_quarters": [{"period": q["period"], "revenue": q["revenue"], "eps": q["eps"],
                                "eps_source": q.get("eps_source"), "available_at": q["available_at"],
                                "eps_per_1000e8": round(1000 * q["eps"] / q["revenue"], 4)} for q in last4],
            "estimate": {"low": lo, "base": base, "high": hi},
            "formula": f"{target} EPS ≈ 季營收 × 近四季「EPS／營收」的最低、平均、最高"}


def nowcast(ticker: str, cutoff_at: str, report_version_id: str | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {"ticker": ticker, "cutoff_at": cutoff_at, "report_version_id": report_version_id}
    paths = _snapshot_for(cutoff_at)
    if paths is None:
        return {**out, "status": "no_snapshot", "message": "這份報告的資料截止沒有對應的前瞻快照，無法推估。"}
    as_of = _ts(cutoff_at)
    snap = json.loads(paths[0].read_text(encoding="utf-8"))
    fin = (snap.get("financials") or {}).get(ticker)
    if not fin:
        return {**out, "status": "no_snapshot", "message": "快照裡沒有這家公司的財報。"}
    out["company"] = fin.get("company_name")
    rows = _evidence(paths[1], ticker, as_of)
    quarters = [q for q in fin["quarters"] if q.get("available_at") and _ts(q["available_at"]) <= as_of]
    if quarters:
        target = _next_period(max(q["period"] for q in quarters))
        reported = _already_reported(rows, ticker, target)
        if reported:
            # Retro nowcast: the same method with only what was public one second before the quarter's own
            # report, i.e. what an analyst could have estimated in the window. Not compared with the reported
            # EPS here (no scoring); the reported figure is shown as the published fact it is.
            before = _ts(reported["available_at"]) - timedelta(seconds=1)
            retro = _estimate(fin, rows, ticker, before, target) | {"as_of": before.isoformat()}
            return {**out, "status": "already_reported", "target_period": target, "reported": reported,
                    "retro": retro,
                    "message": f"{target} 的財報在資料截止前已公布，不需要推估；下面是回溯推估。"}
    return {**out, **_estimate(fin, rows, ticker, as_of)}


def build(published: list[dict[str, Any]]) -> dict[str, Any]:
    """One nowcast per ticker, at the cutoff of that ticker's latest published (non-fixture) report."""
    latest: dict[str, dict[str, Any]] = {}
    for v in published:
        rep = v["report"]
        t = rep["ticker"]
        if t not in latest or v.get("version_no", 0) > latest[t].get("version_no", 0):
            latest[t] = v
    items = [nowcast(v["report"]["ticker"], v["report"]["cutoff_at"], v["report_version_id"])
             for _, v in sorted(latest.items())]
    for it, v in zip(items, [latest[k] for k in sorted(latest)]):
        it["report_version_no"] = v.get("version_no")
    return {"ok": True, "label": LABEL, "caveats": CAVEATS, "items": items}
