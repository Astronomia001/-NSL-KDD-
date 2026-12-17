# -*- coding: utf-8 -*-
"""检查历年样本的排版细节：封面段落、表格单元格内段落数与字体字号。"""
import io
import sys

from docx import Document
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PATH = sys.argv[1]
doc = Document(PATH)


def run_fmt(r):
    rpr = r._element.rPr
    name = east = sz = bold = None
    if rpr is not None:
        rf = rpr.find(qn("w:rFonts"))
        if rf is not None:
            name = rf.get(qn("w:ascii"))
            east = rf.get(qn("w:eastAsia"))
        s = rpr.find(qn("w:sz"))
        if s is not None:
            sz = int(s.get(qn("w:val"))) / 2
        if rpr.find(qn("w:b")) is not None:
            bold = True
    return f"{name}/{east} {sz}pt bold={bold}"


print("===== 封面段落 =====")
for i, p in enumerate(doc.paragraphs):
    t = p.text.strip()
    if not t:
        continue
    pf = p.paragraph_format
    print(f"P{i:02d} [{p.style.name}] {t[:60]!r}")
    print(f"     align={pf.alignment} first={pf.first_line_indent} left={pf.left_indent} "
          f"before={pf.space_before} after={pf.space_after} line={pf.line_spacing}")
    if p.runs:
        print("     run0:", run_fmt(p.runs[0]))

print("\n===== 表格 =====")
for ti, t in enumerate(doc.tables):
    print(f"TABLE {ti}: rows={len(t.rows)} cols={len(t.columns)}")
    for ri, row in enumerate(t.rows):
        for ci, cell in enumerate(row.cells):
            paras = cell.paragraphs
            print(f"  R{ri}C{ci}: {len(paras)} 段")
            for pi, pp in enumerate(paras[:6]):
                pf = pp.paragraph_format
                txt = pp.text.strip()
                if not txt:
                    continue
                print(f"     p{pi}: {txt[:50]!r}")
                print(f"          align={pf.alignment} first={pf.first_line_indent} "
                      f"line={pf.line_spacing} before={pf.space_before} after={pf.space_after}")
                if pp.runs:
                    print("          run0:", run_fmt(pp.runs[0]))
