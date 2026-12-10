#!/usr/bin/env python3
"""把論文稿 docs/v12-thesis-draft.md 轉成 Word 檔 report/thesis-content-v1.docx。

排版依國立臺灣大學政治學系〈論文寫作參考格式〉（民國 99 年 2 月）：
- A4；上 3、下 2、左 3、右 3 公分。
- 內文新細明體 12 號、1.5 倍行高，英文 Times New Roman 12 號；標題標楷體粗體。
- 章：標楷體 24 號粗體置中，每章另起一頁；節：標楷體 22 號粗體置中；
  壹、：標楷體 16 號粗體；一、：新細明體 14 號粗體。
- 表的標題在表上方，圖的標題在圖下方（新細明體 12 號粗體置中），註與資料來源 10 號。
- 裝訂順序：封面、中文摘要、英文摘要、目錄、圖目次、表目次、正文、參考文獻、附錄。
- 頁碼置於頁面正中下方：摘要與目錄用羅馬數字，正文起用阿拉伯數字連續編號。

原稿的寫法（只用標準函式庫，不需要 pandoc）：
- 開頭 YAML 區塊放封面欄位。
- `# 摘要`、`# ABSTRACT` 是前置頁；之後第一個 `# ` 標題起是正文。
- `#` 章（或參考文獻、附錄）、`##` 節、`###` 壹、`####` 一、。
- 表：標題行（「表 5-1　…」或「附表 1　…」）緊接表格；表後以「註：」「資料來源：」開頭的段落排成小字。
- 圖：`![圖 3-1　標題](相對路徑){width=60%}`，標題排在圖下方。
- 清單：`- ` 開頭，標號請寫在文字裡（例如「（一）」）。
- 粗體 `**…**`、斜體 `*…*`、註腳 `[^id]` 與 `[^id]: 說明`。

用法：python scripts/build_thesis_docx.py [--src 原稿] [--out 輸出檔]
Word 開啟時會詢問是否更新欄位，選「是」即可產生目錄與圖表目次的頁碼。
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import struct
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs" / "v12-thesis-draft.md"
OUT = ROOT / "report" / "thesis-content-v1.docx"

PAGE_W, PAGE_H = 11906, 16838                      # A4（twip）
MARGIN = {"top": 1701, "right": 1701, "bottom": 1134, "left": 1701}   # 3、3、2、3 公分
COVER_MARGIN = {"top": 2268, "right": 1701, "bottom": 1701, "left": 1701}  # 封面上留白 4、下留白 3 公分
TEXT_W = PAGE_W - MARGIN["left"] - MARGIN["right"]  # 8504 twip ≈ 15 公分
EMU_PER_TWIP = 635

ZH_BODY, ZH_HEAD, EN = "新細明體", "標楷體", "Times New Roman"

NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')

# --------------------------------------------------------------------------- run / paragraph helpers

RPR_ORDER = ["rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "color", "sz", "szCs", "vertAlign", "lang"]


def rpr(**p) -> str:
    """依 schema 順序輸出 <w:rPr>。"""
    parts = []
    for key in RPR_ORDER:
        if key not in p or p[key] in (None, False):
            continue
        v = p[key]
        if key == "rFonts":
            ea, asc = v
            parts.append(f'<w:rFonts w:ascii="{asc}" w:hAnsi="{asc}" w:eastAsia="{ea}" w:cs="{asc}"/>')
        elif key in ("b", "bCs", "i", "iCs", "caps"):
            parts.append(f"<w:{key}/>")
        elif key in ("sz", "szCs"):
            parts.append(f'<w:{key} w:val="{v}"/>')
        elif key == "lang":
            parts.append(f'<w:lang w:val="{v[0]}" w:eastAsia="{v[1]}"/>')
        else:
            parts.append(f'<w:{key} w:val="{v}"/>')
    return f"<w:rPr>{''.join(parts)}</w:rPr>" if parts else ""


def bold_props(props: dict) -> dict:
    return {**props, "b": True, "bCs": True}


def italic_props(props: dict) -> dict:
    return {**props, "i": True, "iCs": True}


def run(text: str, **props) -> str:
    return f'<w:r>{rpr(**props)}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


PPR_ORDER = ["pStyle", "keepNext", "keepLines", "pageBreakBefore", "widowControl", "tabs",
             "spacing", "ind", "jc", "outlineLvl"]


def ppr(**p) -> str:
    parts = []
    for key in PPR_ORDER:
        if key not in p or p[key] is None:
            continue
        v = p[key]
        if key == "pStyle":
            parts.append(f'<w:pStyle w:val="{v}"/>')
        elif key in ("keepNext", "keepLines", "widowControl"):
            parts.append(f"<w:{key}/>" if v else f'<w:{key} w:val="0"/>')
        elif key == "pageBreakBefore":
            parts.append("<w:pageBreakBefore/>" if v else '<w:pageBreakBefore w:val="0"/>')
        elif key == "tabs":
            parts.append(v)
        elif key in ("spacing", "ind"):
            attrs = " ".join(f'w:{k}="{x}"' for k, x in v.items())
            parts.append(f"<w:{key} {attrs}/>")
        elif key in ("jc", "outlineLvl"):
            parts.append(f'<w:{key} w:val="{v}"/>')
    return f"<w:pPr>{''.join(parts)}</w:pPr>" if parts else ""


def para(content: str, **p) -> str:
    return f"<w:p>{ppr(**p)}{content}</w:p>"


INLINE = re.compile(r"(\*\*.+?\*\*|\[\^[^\]]+\]|`[^`]+`|(?<![\w*])\*[^*\s][^*]*?\*(?![\w*]))")


class Doc:
    def __init__(self) -> None:
        self.footnotes: dict[str, str] = {}
        self.fn_ids: dict[str, int] = {}
        self.images: list[tuple[str, bytes]] = []   # (rId, png bytes)
        self.next_docpr = 1

    # ----------------------------------------------------------------- inline
    def inline(self, text: str, **props) -> str:
        out, pos = [], 0
        for m in INLINE.finditer(text):
            if m.start() > pos:
                out.append(run(text[pos:m.start()], **props))
            tok = m.group(0)
            if tok.startswith("**"):
                out.append(self.inline(tok[2:-2], **bold_props(props)))
            elif tok.startswith("[^"):
                out.append(self.footnote_ref(tok[2:-1]))
            elif tok.startswith("`"):
                out.append(run(tok[1:-1], **props))
            else:
                out.append(run(tok[1:-1], **italic_props(props)))
            pos = m.end()
        if pos < len(text):
            out.append(run(text[pos:], **props))
        return "".join(out)

    def footnote_ref(self, key: str) -> str:
        if key not in self.fn_ids:
            self.fn_ids[key] = len(self.fn_ids) + 1
        return (f'<w:r>{rpr(rStyle="FootnoteReference")}'
                f'<w:footnoteReference w:id="{self.fn_ids[key]}"/></w:r>')

    # ----------------------------------------------------------------- images
    def image(self, path: Path, width_pct: float, alt: str) -> str:
        data = path.read_bytes()
        if data[:8] != b"\x89PNG\r\n\x1a\n":
            raise SystemExit(f"只支援 PNG：{path}")
        w_px, h_px = struct.unpack(">II", data[16:24])
        cx = int(TEXT_W * EMU_PER_TWIP * width_pct / 100)
        cy = int(cx * h_px / w_px)
        rid = f"rIdImg{len(self.images) + 1}"
        self.images.append((rid, data))
        n = self.next_docpr
        self.next_docpr += 1
        return (
            f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
            f'<wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{n}" name="圖片 {n}" descr="{escape(alt, {chr(34): "&quot;"})}"/>'
            f'<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:pic><pic:nvPicPr><pic:cNvPr id="{n}" name="image{n}.png"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
            f'</a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')

    # ----------------------------------------------------------------- tables
    def table(self, rows: list[list[str]]) -> str:
        ncol = max(len(r) for r in rows)
        rows = [r + [""] * (ncol - len(r)) for r in rows]

        def vis(s: str) -> float:
            s = re.sub(r"[*`]", "", s)
            return sum(1.0 if ord(c) > 0x2E80 else 0.55 for c in s)

        natural = [max(vis(r[c]) for r in rows) for c in range(ncol)]
        fixed = [int((n + 1.3) * 240) if n <= 8.5 else 0 for n in natural]   # 12 號字一個全形字約 240 twip
        flex = [c for c in range(ncol) if not fixed[c]]
        remaining = TEXT_W - sum(fixed)
        if flex and remaining >= 1200 * len(flex):
            wts = {c: min(max(natural[c], 3.0), 28.0) for c in flex}
            tot = sum(wts.values())
            widths = [fixed[c] or int(remaining * wts[c] / tot) for c in range(ncol)]
        elif not flex:
            widths = [int(TEXT_W * f / sum(fixed)) for f in fixed]
        else:
            wts = [min(max(n, 3.0), 28.0) for n in natural]
            widths = [int(TEXT_W * w / sum(wts)) for w in wts]
        widths[-1] += TEXT_W - sum(widths)
        border = '<w:{0} w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        borders = "".join(border.format(b) for b in ("top", "left", "bottom", "right", "insideH", "insideV"))
        out = [f'<w:tbl><w:tblPr><w:tblW w:w="{TEXT_W}" w:type="dxa"/><w:jc w:val="center"/>'
               f'<w:tblBorders>{borders}</w:tblBorders><w:tblLayout w:type="fixed"/>'
               f'<w:tblCellMar><w:left w:w="85" w:type="dxa"/><w:right w:w="85" w:type="dxa"/></w:tblCellMar>'
               f'<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="0" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/></w:tblPr>',
               "<w:tblGrid>" + "".join(f'<w:gridCol w:w="{w}"/>' for w in widths) + "</w:tblGrid>"]
        for i, row in enumerate(rows):
            head = i == 0
            tr = ["<w:tr><w:trPr><w:cantSplit/>" + ("<w:tblHeader/>" if head else "") + "</w:trPr>"]
            for c, cell in enumerate(row):
                shd = '<w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/>' if head else ""
                short = vis(cell) <= 9 or head
                content = self.inline(cell, **({"b": True, "bCs": True} if head else {}))
                tr.append(f'<w:tc><w:tcPr><w:tcW w:w="{widths[c]}" w:type="dxa"/>{shd}<w:vAlign w:val="center"/></w:tcPr>'
                          + para(content, pStyle="TableText", jc="center" if short else "left") + "</w:tc>")
            tr.append("</w:tr>")
            out.append("".join(tr))
        out.append("</w:tbl>")
        return "".join(out)


# --------------------------------------------------------------------------- source parsing

def parse_front_matter(text: str) -> tuple[dict, str]:
    meta = {}
    if text.startswith("---\n"):
        end = text.index("\n---", 4)
        for line in text[4:end].splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip().strip('"')
        text = text[end + 4:]
    return meta, text


def split_blocks(body: str) -> list[list[str]]:
    blocks, cur = [], []
    for line in body.splitlines():
        if line.strip() == "":
            if cur:
                blocks.append(cur)
                cur = []
        elif line.startswith("#") or line.startswith("!["):
            if cur:
                blocks.append(cur)
            blocks.append([line])
            cur = []
        elif line.startswith("|") and cur and not cur[0].startswith("|"):
            blocks.append(cur)
            cur = [line]
        elif cur and cur[0].startswith("|") and not line.startswith("|"):
            blocks.append(cur)
            cur = [line]
        else:
            cur.append(line)
    if cur:
        blocks.append(cur)
    return blocks


CAPTION_TBL = re.compile(r"^(表 [\d０-９]+[-－][\d０-９]+|附表 \d+)　")
CAPTION_FIG = re.compile(r"^!\[(.+?)\]\((.+?)\)(\{width=(\d+)%\})?\s*$")
FOOTDEF = re.compile(r"^\[\^([^\]]+)\]:\s*(.*)$")


def cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


# --------------------------------------------------------------------------- document assembly

def toc_field(instr: str, entries: list[tuple[str, int]]) -> str:
    """目錄欄位。快取內容先列出標題（無頁碼），Word 開啟更新欄位後補上頁碼。"""
    tabs = f'<w:tabs><w:tab w:val="right" w:leader="dot" w:pos="{TEXT_W - 100}"/></w:tabs>'
    if not entries:
        entries = [("（請在 Word 中更新欄位）", 1)]
    paras = []
    for i, (text, lvl) in enumerate(entries):
        start = (f'<w:r><w:fldChar w:fldCharType="begin" w:dirty="true"/></w:r>'
                 f'<w:r><w:instrText xml:space="preserve"> {escape(instr)} </w:instrText></w:r>'
                 f'<w:r><w:fldChar w:fldCharType="separate"/></w:r>') if i == 0 else ""
        end = '<w:r><w:fldChar w:fldCharType="end"/></w:r>' if i == len(entries) - 1 else ""
        paras.append(para(start + run(text) + "<w:r><w:tab/></w:r>" + end,
                          pStyle=f"TOC{lvl}", tabs=tabs))
    return "".join(paras)


def sect(kind: str) -> str:
    pg = f'<w:pgSz w:w="{PAGE_W}" w:h="{PAGE_H}"/>'
    m = COVER_MARGIN if kind == "cover" else MARGIN
    mar = (f'<w:pgMar w:top="{m["top"]}" w:right="{m["right"]}" w:bottom="{m["bottom"]}" '
           f'w:left="{m["left"]}" w:header="851" w:footer="567" w:gutter="0"/>')
    foot = '' if kind == "cover" else '<w:footerReference w:type="default" r:id="rIdFooter1"/>'
    num = {"cover": "", "front": '<w:pgNumType w:fmt="upperRoman" w:start="1"/>',
           "body": '<w:pgNumType w:fmt="decimal" w:start="1"/>'}[kind]
    return f'<w:sectPr>{foot}<w:type w:val="nextPage"/>{pg}{mar}{num}<w:cols w:space="425"/><w:docGrid w:linePitch="360"/></w:sectPr>'


def build(src: Path) -> tuple[str, Doc, dict]:
    doc = Doc()
    meta, body = parse_front_matter(src.read_text(encoding="utf-8"))
    blocks = split_blocks(body)

    # 註腳定義先收集
    kept = []
    for b in blocks:
        m = FOOTDEF.match(b[0])
        if m and len(b) == 1:
            doc.footnotes[m.group(1)] = m.group(2)
        else:
            kept.append(b)
    blocks = kept

    # 先掃一遍，取得目錄與圖表目次的快取內容
    toc, figs, tbls = [], [], []
    for b in blocks:
        line = b[0]
        if line.startswith("# "):
            t = line[2:].strip()
            toc.append((t if t != "ABSTRACT" else "ABSTRACT", 1))
        elif line.startswith("## "):
            toc.append((line[3:].strip(), 2))
        elif CAPTION_FIG.match(line):
            figs.append((CAPTION_FIG.match(line).group(1), 1))
        elif CAPTION_TBL.match(line) and len(b) == 1:
            tbls.append((line.strip(), 1))

    out: list[str] = []
    # ------------------------------------------------------------- 封面（各行置中，1.5 倍行高以固定行高表示）
    def cover(key: str, size_pt: int, before: int = 0) -> str:
        line = int(size_pt * 1.5 * 20)
        return para(run(meta.get(key, ""), rFonts=(ZH_HEAD, EN), sz=size_pt * 2, szCs=size_pt * 2), pStyle="Cover",
                    spacing={"before": before, "after": 0, "line": line, "lineRule": "exact"})
    out += [cover("school", 18), cover("report_type", 18),
            cover("dept_en", 14, 120), cover("college_en", 14), cover("univ_en", 16), cover("report_type_en", 16),
            cover("title", 18, 720), cover("title_en", 18),
            cover("authors", 18, 720), cover("authors_en", 18),
            cover("advisor", 18, 480), cover("advisor_en", 18),
            cover("date", 18, 720), cover("date_en", 18)]
    out.append(f'<w:p><w:pPr><w:pStyle w:val="Cover"/>{sect("cover")}</w:pPr></w:p>')

    # ------------------------------------------------------------- 前置頁與正文
    mode = "front"
    first_in_section = True
    current_h1 = ""
    i = 0
    while i < len(blocks):
        b = blocks[i]
        line = b[0]
        if line.startswith("# "):
            title = line[2:].strip()
            current_h1 = title
            if mode in ("front", "abstract_en") and title not in ("摘要", "ABSTRACT"):
                # 前置頁結束：插入目錄、圖目次、表目次，然後換節
                out.append(para(run("目　錄"), pStyle="FrontTitleNoToc", pageBreakBefore=True))
                out.append(toc_field('TOC \\o "1-2" \\h \\z \\u', toc))
                out.append(para(run("圖目次"), pStyle="FrontTitleNoToc", pageBreakBefore=True))
                out.append(toc_field('TOC \\h \\z \\t "FigCaption,1"', figs))
                out.append(para(run("表目次"), pStyle="FrontTitleNoToc", pageBreakBefore=True))
                out.append(toc_field('TOC \\h \\z \\t "TblCaption,1"', tbls))
                out.append(f"<w:p><w:pPr>{sect('front')}</w:pPr></w:p>")
                mode = "body"
                first_in_section = True
            if title == "ABSTRACT":
                out.append(para(run("ABSTRACT"), pStyle="EnAbstractTitle", pageBreakBefore=True))
                head = [(meta.get("title_en", "").upper(), "c"), ("by", "c"), (meta.get("authors_en", ""), "c"),
                        (meta.get("date_en", ""), "c"), ("", "l"),
                        (f"ADVISOR: {meta.get('advisor_name_en', '')}", "l"),
                        (f"DEPARTMENT: {meta.get('department_en', '')}", "l"),
                        (f"KEY WORDS: {meta.get('keywords_en', '')}", "l")]
                for text, al in head:
                    out.append(para(run(text), pStyle="EnAbstractHead", jc="center" if al == "c" else "left"))
                mode = "abstract_en"
            else:
                style = "FrontTitle" if title == "摘要" else "Heading1"
                if first_in_section:
                    pbb = False if style == "Heading1" else None
                else:
                    pbb = True
                out.append(para(run(title), pStyle=style, pageBreakBefore=pbb))
            first_in_section = False
            i += 1
            continue
        if line.startswith("## "):
            out.append(para(run(line[3:].strip()), pStyle="Heading2"))
            i += 1
            continue
        if line.startswith("### "):
            out.append(para(run(line[4:].strip()), pStyle="Heading3"))
            i += 1
            continue
        if line.startswith("#### "):
            out.append(para(run(line[5:].strip()), pStyle="Heading4"))
            i += 1
            continue
        m = CAPTION_FIG.match(line)
        if m:
            cap, rel, _, pct = m.groups()
            path = (src.parent / rel).resolve()
            out.append(para(doc.image(path, float(pct or 60), cap), pStyle="Figure", keepNext=True))
            out.append(para(run(cap), pStyle="FigCaption"))
            i += 1
            continue
        if CAPTION_TBL.match(line) and len(b) == 1 and i + 1 < len(blocks) and blocks[i + 1][0].startswith("|"):
            rows = [cells(x) for x in blocks[i + 1] if not re.match(r"^\|\s*:?-{2,}", x)]
            out.append(para(doc.inline(line.strip()), pStyle="TblCaption", keepNext=None if len(rows) <= 13 else False))
            out.append(doc.table(rows))
            i += 2
            # 表後的註與資料來源
            while i < len(blocks) and re.match(r"^(註|資料來源)：", blocks[i][0]):
                out.append(para(doc.inline(" ".join(blocks[i])), pStyle="TblNote"))
                i += 1
            continue
        if line.startswith("- "):
            for item in b:
                text = item[2:].strip() if item.startswith("- ") else item.strip()
                out.append(para(doc.inline(text), pStyle="ListPara"))
            i += 1
            continue
        text = " ".join(x.strip() for x in b)
        if mode == "abstract_en":
            out.append(para(doc.inline(text), pStyle="EnAbstract"))
        elif text.startswith("**關鍵詞**") or text.startswith("關鍵詞："):
            out.append(para(doc.inline(text), pStyle="Keywords"))
        elif current_h1 == "參考文獻":
            out.append(para(doc.inline(text), pStyle="RefEntry"))
        else:
            out.append(para(doc.inline(text), pStyle="Normal"))
        i += 1

    body_xml = "".join(out) + sect("body")
    return f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {NS}><w:body>{body_xml}</w:body></w:document>', doc, meta


# --------------------------------------------------------------------------- package parts

def style(sid: str, name: str, *, kind: str = "paragraph", based: str | None = None, nxt: str | None = None,
          p: str = "", r: str = "", default: bool = False, extra: str = "") -> str:
    d = ' w:default="1"' if default else ""
    s = f'<w:style w:type="{kind}"{d} w:styleId="{sid}"><w:name w:val="{name}"/>'
    if based:
        s += f'<w:basedOn w:val="{based}"/>'
    if nxt:
        s += f'<w:next w:val="{nxt}"/>'
    s += extra + "<w:qFormat/>"
    if p:
        s += f"<w:pPr>{p}</w:pPr>"
    if r:
        s += f"<w:rPr>{r}</w:rPr>"
    return s + "</w:style>"


def fonts(ea: str, asc: str = EN) -> str:
    return f'<w:rFonts w:ascii="{asc}" w:hAnsi="{asc}" w:eastAsia="{ea}" w:cs="{asc}"/>'


def sz(half_pts: int) -> str:
    return f'<w:sz w:val="{half_pts}"/><w:szCs w:val="{half_pts}"/>'


def styles_xml() -> str:
    B = "<w:b/><w:bCs/>"
    toc_tab = f'<w:tabs><w:tab w:val="right" w:leader="dot" w:pos="{TEXT_W - 100}"/></w:tabs>'
    st = [
        style("Normal", "Normal", default=True,
              p='<w:spacing w:after="0" w:line="360" w:lineRule="auto"/><w:ind w:firstLine="480"/><w:jc w:val="both"/>',
              r=fonts(ZH_BODY) + sz(24)),
        style("Heading1", "heading 1", based="Normal", nxt="Normal",
              p='<w:keepNext/><w:keepLines/><w:pageBreakBefore/><w:spacing w:before="0" w:after="360" w:line="360" w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="center"/><w:outlineLvl w:val="0"/>',
              r=fonts(ZH_HEAD) + B + sz(48)),
        style("Heading2", "heading 2", based="Normal", nxt="Normal",
              p='<w:keepNext/><w:keepLines/><w:spacing w:before="360" w:after="240" w:line="360" w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="center"/><w:outlineLvl w:val="1"/>',
              r=fonts(ZH_HEAD) + B + sz(44)),
        style("Heading3", "heading 3", based="Normal", nxt="Normal",
              p='<w:keepNext/><w:keepLines/><w:spacing w:before="240" w:after="120" w:line="360" w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="left"/><w:outlineLvl w:val="2"/>',
              r=fonts(ZH_HEAD) + B + sz(32)),
        style("Heading4", "heading 4", based="Normal", nxt="Normal",
              p='<w:keepNext/><w:keepLines/><w:spacing w:before="120" w:after="60" w:line="360" w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="left"/><w:outlineLvl w:val="3"/>',
              r=fonts(ZH_BODY) + B + sz(28)),
        style("FrontTitle", "Front Title", based="Normal", nxt="Normal",
              p='<w:keepNext/><w:spacing w:before="0" w:after="360" w:line="360" w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="center"/><w:outlineLvl w:val="0"/>',
              r=fonts(ZH_HEAD) + B + sz(48)),
        style("FrontTitleNoToc", "Front Title No Toc", based="Normal", nxt="Normal",
              p='<w:keepNext/><w:spacing w:before="0" w:after="360" w:line="360" w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="center"/>',
              r=fonts(ZH_HEAD) + B + sz(48)),
        style("Cover", "Cover Line", based="Normal",
              p='<w:spacing w:after="0" w:line="360" w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="center"/>',
              r=fonts(ZH_HEAD) + sz(36)),
        style("EnAbstractTitle", "Abstract Title", based="Normal", nxt="EnAbstractHead",
              p='<w:keepNext/><w:spacing w:before="0" w:after="240" w:line="240" w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="center"/><w:outlineLvl w:val="0"/>',
              r=fonts(EN) + B + sz(28)),
        style("EnAbstractHead", "Abstract Head", based="Normal",
              p='<w:spacing w:after="60" w:line="240" w:lineRule="auto"/><w:ind w:firstLine="0"/>',
              r=fonts(EN) + sz(24)),
        style("EnAbstract", "Abstract Body", based="Normal",
              p='<w:spacing w:before="120" w:after="120" w:line="240" w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="both"/>',
              r=fonts(EN) + sz(24)),
        style("Keywords", "Keywords", based="Normal",
              p='<w:spacing w:before="240"/><w:ind w:firstLine="0"/>'),
        style("ListPara", "List Paragraph", based="Normal",
              p='<w:ind w:left="720" w:hanging="720"/>'),
        style("RefEntry", "Reference Entry", based="Normal",
              p='<w:ind w:left="480" w:hanging="480"/><w:jc w:val="left"/>'),
        style("TableText", "Table Text", based="Normal",
              p='<w:spacing w:before="40" w:after="40" w:line="240" w:lineRule="auto"/><w:ind w:firstLine="0"/>',
              r=sz(24)),
        style("TblCaption", "TblCaption", based="Normal", nxt="Normal",
              p='<w:keepNext/><w:spacing w:before="240" w:after="120" w:line="240" w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="center"/>',
              r=B + sz(24)),
        style("FigCaption", "FigCaption", based="Normal", nxt="Normal",
              p='<w:spacing w:before="120" w:after="240" w:line="240" w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="center"/>',
              r=B + sz(24)),
        style("Figure", "Figure", based="Normal", nxt="FigCaption",
              p='<w:keepNext/><w:spacing w:before="240" w:after="0" w:line="240" w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="center"/>'),
        style("TblNote", "Table Note", based="Normal",
              p='<w:spacing w:before="60" w:after="240" w:line="240" w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="left"/>',
              r=sz(20)),
        style("TOC1", "toc 1", based="Normal", nxt="Normal",
              p=toc_tab + '<w:spacing w:after="0" w:line="360" w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="left"/>',
              r=sz(28)),
        style("TOC2", "toc 2", based="Normal", nxt="Normal",
              p=toc_tab + '<w:spacing w:after="0" w:line="360" w:lineRule="auto"/><w:ind w:left="560" w:firstLine="0"/><w:jc w:val="left"/>',
              r=sz(28)),
        style("FootnoteText", "footnote text", based="Normal",
              p='<w:spacing w:after="0" w:line="240" w:lineRule="auto"/><w:ind w:firstLine="0"/>',
              r=sz(20)),
        style("FootnoteReference", "footnote reference", kind="character",
              r='<w:vertAlign w:val="superscript"/>'),
        style("Footer", "footer", based="Normal",
              p='<w:spacing w:after="0" w:line="240" w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="center"/>',
              r=sz(20)),
    ]
    defaults = ('<w:docDefaults><w:rPrDefault><w:rPr>' + fonts(ZH_BODY) + sz(24) +
                '<w:lang w:val="en-US" w:eastAsia="zh-TW"/></w:rPr></w:rPrDefault>'
                '<w:pPrDefault><w:pPr><w:spacing w:after="0" w:line="360" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>')
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            + defaults + "".join(st) + "</w:styles>")


def footnotes_xml(doc: Doc) -> str:
    sep = ('<w:footnote w:type="separator" w:id="-1"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>'
           '<w:r><w:separator/></w:r></w:p></w:footnote>'
           '<w:footnote w:type="continuationSeparator" w:id="0"><w:p><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>'
           '<w:r><w:continuationSeparator/></w:r></w:p></w:footnote>')
    notes = []
    for key, fid in doc.fn_ids.items():
        text = doc.footnotes.get(key)
        if text is None:
            raise SystemExit(f"註腳 [^{key}] 沒有說明文字")
        notes.append(f'<w:footnote w:id="{fid}"><w:p>{ppr(pStyle="FootnoteText")}'
                     f'<w:r>{rpr(rStyle="FootnoteReference")}<w:footnoteRef/></w:r>'
                     f'{run(" ")}{doc.inline(text)}</w:p></w:footnote>')
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:footnotes {NS}>' + sep + "".join(notes) + "</w:footnotes>")


FOOTER = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
          f'<w:ftr {NS}><w:p><w:pPr><w:pStyle w:val="Footer"/></w:pPr>'
          '<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
          '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r>'
          '</w:p></w:ftr>')

SETTINGS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:zoom w:percent="100"/><w:defaultTabStop w:val="480"/>'
            '<w:characterSpacingControl w:val="compressPunctuation"/><w:updateFields w:val="true"/>'
            '<w:footnotePr><w:footnote w:id="-1"/><w:footnote w:id="0"/></w:footnotePr>'
            '<w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat>'
            '</w:settings>')

FONT_TABLE = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<w:fonts xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
              '<w:font w:name="新細明體"><w:altName w:val="PMingLiU"/><w:charset w:val="88"/><w:family w:val="roman"/><w:pitch w:val="variable"/></w:font>'
              '<w:font w:name="標楷體"><w:altName w:val="DFKai-SB"/><w:charset w:val="88"/><w:family w:val="script"/><w:pitch w:val="fixed"/></w:font>'
              '<w:font w:name="Times New Roman"><w:charset w:val="00"/><w:family w:val="roman"/><w:pitch w:val="variable"/></w:font>'
              '</w:fonts>')


def content_types(doc: Doc) -> str:
    o = "application/vnd.openxmlformats-officedocument.wordprocessingml"
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Default Extension="png" ContentType="image/png"/>'
            f'<Override PartName="/word/document.xml" ContentType="{o}.document.main+xml"/>'
            f'<Override PartName="/word/styles.xml" ContentType="{o}.styles+xml"/>'
            f'<Override PartName="/word/settings.xml" ContentType="{o}.settings+xml"/>'
            f'<Override PartName="/word/fontTable.xml" ContentType="{o}.fontTable+xml"/>'
            f'<Override PartName="/word/footnotes.xml" ContentType="{o}.footnotes+xml"/>'
            f'<Override PartName="/word/footer1.xml" ContentType="{o}.footer+xml"/>'
            '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
            '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
            '</Types>')


def document_rels(doc: Doc) -> str:
    base = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    rels = [("rIdStyles", "styles", "styles.xml"), ("rIdSettings", "settings", "settings.xml"),
            ("rIdFonts", "fontTable", "fontTable.xml"), ("rIdFootnotes", "footnotes", "footnotes.xml"),
            ("rIdFooter1", "footer", "footer1.xml")]
    rels += [(rid, "image", f"media/image{n}.png") for n, (rid, _) in enumerate(doc.images, 1)]
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + "".join(f'<Relationship Id="{i}" Type="{base}/{t}" Target="{tg}"/>' for i, t, tg in rels)
            + "</Relationships>")


ROOT_RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
             '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
             '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
             '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
             '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>'
             '</Relationships>')


def core_xml(meta: dict) -> str:
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
            'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            f'<dc:title>{escape(meta.get("title", ""))}</dc:title><dc:creator>fintech-agent</dc:creator>'
            f'<dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created>'
            f'<dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified>'
            '</cp:coreProperties>')


APP_XML = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
           '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
           '<Application>build_thesis_docx.py</Application></Properties>')


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--src", type=Path, default=SRC)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args(argv)
    document, doc, meta = build(args.src)
    parts = {
        "[Content_Types].xml": content_types(doc), "_rels/.rels": ROOT_RELS,
        "docProps/core.xml": core_xml(meta), "docProps/app.xml": APP_XML,
        "word/document.xml": document, "word/styles.xml": styles_xml(), "word/settings.xml": SETTINGS,
        "word/fontTable.xml": FONT_TABLE, "word/footnotes.xml": footnotes_xml(doc), "word/footer1.xml": FOOTER,
        "word/_rels/document.xml.rels": document_rels(doc),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, xml in parts.items():
            z.writestr(name, xml.encode("utf-8"))
        for n, (_, data) in enumerate(doc.images, 1):
            z.writestr(f"word/media/image{n}.png", data)
    print(f"寫入 {args.out.relative_to(ROOT) if args.out.is_relative_to(ROOT) else args.out}"
          f"（圖 {len(doc.images)}、註腳 {len(doc.fn_ids)}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
