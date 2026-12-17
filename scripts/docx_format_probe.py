# -*- coding: utf-8 -*-
"""查看 Word 模板的样式与代表性段落格式（字体/字号/行距），用于复刻论文排版。"""
import io
import sys
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

path = sys.argv[1]
doc = Document(path)


def rpr_info(p):
    info = []
    for r in p.runs[:1]:
        rpr = r._element.rPr
        size = None
        font = None
        bold = None
        east = None
        if rpr is not None:
            if rpr.find(qn("w:rFonts")) is not None:
                font = rpr.find(qn("w:rFonts")).get(qn("w:ascii"))
                east = rpr.find(qn("w:rFonts")).get(qn("w:eastAsia"))
            sz = rpr.find(qn("w:sz"))
            if sz is not None:
                size = int(sz.get(qn("w:val"))) / 2
            b = rpr.find(qn("w:b"))
            if b is not None:
                bold = True
        info.append(f"font={font}/{east} sz={size} bold={bold}")
    pf = p.paragraph_format
    align = pf.alignment
    ind = pf.first_line_indent.pt if pf.first_line_indent else None
    ls = pf.line_spacing
    return f"{'|'.join(info)} align={align} firstline={ind} line_spacing={ls} style={p.style.name}"


print("===== 样式 =====")
for s in doc.styles:
    try:
        f = s.font
        if f.name or f.size:
            print(f"[{s.type}] {s.name}: font={f.name} size={f.size.pt if f.size else None} bold={f.bold}")
    except Exception:
        pass

print()
print("===== 前 60 段有效内容 =====")
n = 0
for i, p in enumerate(doc.paragraphs):
    t = p.text.strip()
    if not t:
        continue
    n += 1
    print(f"{i:3d} {t[:70]!r}")
    print(f"     {rpr_info(p)}")
    if n >= 60:
        break
