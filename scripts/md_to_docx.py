# -*- coding: utf-8 -*-
"""把资料汇编 Markdown 转为排版好的 Word 文档（中文论文常用格式）。"""
import io
import os
import re
import sys

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = (sys.argv[1] if len(sys.argv) > 1 else
       os.path.join(_ROOT, "docs", "资料汇编_NSL-KDD与机器学习异常流量检测.md"))
DST = sys.argv[2] if len(sys.argv) > 2 else SRC[:-3] + ".docx"

BODY_SIZE = 12.0      # 小四
BODY_FONT_CN = "宋体"
BODY_FONT_EN = "Times New Roman"
HEAD_FONT_CN = "黑体"
ACCENT = RGBColor(0x1F, 0x3A, 0x5F)
FIRST_LINE_INDENT = Cm(24 / 72 * 2.54)  # 2 字符（24pt）
LINE_SPACING = 1.25


def set_run_font(run, cn=BODY_FONT_CN, en=BODY_FONT_EN, size=None, bold=None, color=None):
    run.font.name = en
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), cn)
    rfonts.set(qn("w:ascii"), en)
    rfonts.set(qn("w:hAnsi"), en)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color


def add_rich_text(paragraph, text, base_size=10.5, base_bold=False):
    """处理 **加粗**、`代码` 与普通文本的混排。"""
    pattern = re.compile(r"(\*\*.+?\*\*|`[^`]+`)")
    pos = 0
    for m in pattern.finditer(text):
        if m.start() > pos:
            run = paragraph.add_run(text[pos:m.start()])
            set_run_font(run, size=base_size, bold=base_bold)
        token = m.group(0)
        if token.startswith("**"):
            run = paragraph.add_run(token[2:-2])
            set_run_font(run, size=base_size, bold=True)
        else:
            run = paragraph.add_run(token[1:-1])
            set_run_font(run, en="Consolas", size=base_size - 0.5)
            run.font.color.rgb = RGBColor(0xB0, 0x30, 0x30)
        pos = m.end()
    if pos < len(text):
        run = paragraph.add_run(text[pos:])
        set_run_font(run, size=base_size, bold=base_bold)


def shade_cell(cell, hex_color="EAF1F7"):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcpr.append(shd)


def set_cell_margins(table, top=60, bottom=60, left=90, right=90):
    tblpr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for tag, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{tag}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblpr.append(mar)


def set_repeat_header(row):
    trpr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trpr.append(el)


def add_table(doc, header, rows, widths=None):
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(0)
    spacer.paragraph_format.line_spacing = 0.6
    table = doc.add_table(rows=1, cols=len(header))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_cell_margins(table)
    # 固定为版心宽度（A4 减去左右页边距），列宽按"显示宽度"加权分配（中文记 2）
    content_w = Cm(21.0 - 3.0 - 2.6)
    table.width = content_w

    def disp_len(s):
        import unicodedata

        return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
                   for ch in str(s))

    weights = [max(disp_len(h) + sum(disp_len(r[i]) for r in rows if i < len(r))
                   / max(len(rows), 1), 6)
               for i, h in enumerate(header)]
    total = sum(weights)
    col_widths = [int(content_w * w / total) for w in weights]
    for idx, w in enumerate(col_widths):
        table.columns[idx].width = w
    hdr = table.rows[0]
    for i, h in enumerate(header):
        cell = hdr.cells[i]
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(h)
        set_run_font(run, cn=HEAD_FONT_CN, size=9.5, bold=True)
        shade_cell(cell, "DCE6F1")
    set_repeat_header(hdr)
    for r in rows:
        cells = table.add_row().cells
        for i, val in enumerate(r):
            if i >= len(cells):
                break
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            add_rich_text(p, val, base_size=9)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def add_paragraph_spacing(p, before=0, after=4, line=LINE_SPACING):
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line


def build():
    with open(SRC, encoding="utf-8") as f:
        md_lines = f.read().splitlines()

    # 文档内的一级标题用作封面标题
    doc_title = ""
    for ln in md_lines:
        if ln.startswith("# "):
            doc_title = ln[2:].strip()
            break

    doc = Document()
    sec = doc.sections[0]
    sec.page_height = Cm(29.7)
    sec.page_width = Cm(21.0)
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(2.0)
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(2.0)

    normal = doc.styles["Normal"]
    normal.font.name = BODY_FONT_EN
    normal.font.size = Pt(BODY_SIZE)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT_CN)

    # 文档标题（封面）
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_paragraph_spacing(title, before=12, after=6, line=1.5)
    run = title.add_run(doc_title)
    set_run_font(run, cn=HEAD_FONT_CN, size=18, bold=True, color=ACCENT)
    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = sub.add_run("（内部工作文档）")
    set_run_font(run, size=10.5, color=RGBColor(0x66, 0x66, 0x66))
    doc.add_paragraph()

    lines = md_lines
    i = 0
    in_code = False
    code_buf = []
    skipped_title = False
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # 跳过 Markdown 的一级标题与首个说明引用块（已在封面呈现）
        if not skipped_title and stripped.startswith("# "):
            skipped_title = True
            i += 1
            while i < len(lines) and (not lines[i].strip() or lines[i].strip().startswith(">")):
                if lines[i].strip().startswith(">"):
                    text = lines[i].strip().lstrip(">").strip()
                    if text:
                        p = doc.add_paragraph()
                        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        add_paragraph_spacing(p, before=0, after=3)
                        add_rich_text(p, text, base_size=9.5)
                i += 1
            doc.add_paragraph()
            continue

        # 代码块
        if stripped.startswith("```"):
            if in_code:
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Cm(0.8)
                p.paragraph_format.space_before = Pt(4)
                p.paragraph_format.space_after = Pt(4)
                shade = OxmlElement("w:shd")
                shade.set(qn("w:val"), "clear")
                shade.set(qn("w:fill"), "F2F2F2")
                p._p.get_or_add_pPr().append(shade)
                run = p.add_run("\n".join(code_buf))
                set_run_font(run, en="Consolas", size=8.5)
                code_buf = []
                in_code = False
            else:
                in_code = True
            i += 1
            continue
        if in_code:
            code_buf.append(line)
            i += 1
            continue

        if not stripped:
            i += 1
            continue

        # 分隔线
        if stripped == "---":
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            pbdr = OxmlElement("w:pBdr")
            bottom = OxmlElement("w:bottom")
            bottom.set(qn("w:val"), "single")
            bottom.set(qn("w:sz"), "6")
            bottom.set(qn("w:color"), "BFBFBF")
            pbdr.append(bottom)
            p._p.get_or_add_pPr().append(pbdr)
            i += 1
            continue

        # 表格
        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            header = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                rows.append(cells)
                i += 1
            add_table(doc, header, rows)
            continue

        # 标题
        m = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m:
            level = len(m.group(1))
            text = re.sub(r"\*\*(.+?)\*\*", r"\1", m.group(2).strip())
            text = text.replace("`", "")
            p = doc.add_paragraph()
            pf = p.paragraph_format
            pf.space_before = Pt(12 if level == 1 else 10)
            pf.space_after = Pt(8 if level == 1 else 6)
            pf.keep_with_next = True
            if level == 1:
                run = p.add_run(text)
                set_run_font(run, cn=HEAD_FONT_CN, size=15, bold=True, color=ACCENT)
            elif level == 2:
                run = p.add_run(text)
                set_run_font(run, cn=HEAD_FONT_CN, size=14, bold=True, color=ACCENT)
            elif level == 3:
                run = p.add_run(text)
                set_run_font(run, cn=HEAD_FONT_CN, size=12, bold=True)
            else:
                run = p.add_run(text)
                set_run_font(run, cn=HEAD_FONT_CN, size=12, bold=True)
            i += 1
            continue

        # 引用块
        if stripped.startswith(">"):
            text = stripped.lstrip(">").strip()
            p = doc.add_paragraph()
            pf = p.paragraph_format
            pf.left_indent = Cm(0.6)
            pf.space_before = Pt(4)
            pf.space_after = Pt(6)
            pf.line_spacing = 1.3
            pbdr = OxmlElement("w:pBdr")
            left = OxmlElement("w:left")
            left.set(qn("w:val"), "single")
            left.set(qn("w:sz"), "18")
            left.set(qn("w:space"), "8")
            left.set(qn("w:color"), "8EA9C1")
            pbdr.append(left)
            p._p.get_or_add_pPr().append(pbdr)
            shade = OxmlElement("w:shd")
            shade.set(qn("w:val"), "clear")
            shade.set(qn("w:fill"), "F5F8FB")
            p._p.get_or_add_pPr().append(shade)
            add_rich_text(p, text, base_size=10)
            i += 1
            continue

        # 列表
        m = re.match(r"^(\d+)\.\s+(.*)$", stripped)
        if m:
            p = doc.add_paragraph()
            pf = p.paragraph_format
            pf.left_indent = Cm(0.9)
            pf.first_line_indent = Cm(-0.55)
            add_paragraph_spacing(p, before=1, after=3)
            run = p.add_run(f"{m.group(1)}. ")
            set_run_font(run, size=10.5, bold=True)
            add_rich_text(p, m.group(2), base_size=10.5)
            i += 1
            continue

        m = re.match(r"^[-*]\s+(.*)$", stripped)
        if m:
            p = doc.add_paragraph()
            pf = p.paragraph_format
            pf.left_indent = Cm(0.9)
            pf.first_line_indent = Cm(-0.45)
            add_paragraph_spacing(p, before=1, after=3)
            run = p.add_run("• ")
            set_run_font(run, size=10.5)
            add_rich_text(p, m.group(1), base_size=10.5)
            i += 1
            continue

        # 普通段落
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        add_paragraph_spacing(p, before=0, after=5)
        add_rich_text(p, stripped, base_size=10.5)
        i += 1

    doc.save(DST)
    print("saved:", DST)

    # 验证
    d = Document(DST)
    print("paragraphs:", len(d.paragraphs), "tables:", len(d.tables))
    heads = [p.text for p in d.paragraphs if p.text.startswith("第 ") and "章" in p.text]
    print("chapters:", len(heads))
    for h in heads:
        print("  ", h)


if __name__ == "__main__":
    build()
