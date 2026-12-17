# -*- coding: utf-8 -*-
"""提取 Word 文档文本（含表格），用于查看学院文件内容。"""
import io
import sys
from docx import Document

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

path = sys.argv[1]
doc = Document(path)


def iter_block_items(parent):
    from docx.document import Document as _Document
    from docx.table import Table, _Cell
    from docx.text.paragraph import Paragraph
    from docx.oxml.ns import qn
    parent_elm = parent.element.body if isinstance(parent, _Document) else parent._tc
    for child in parent_elm.iterchildren():
        if child.tag == qn("w:p"):
            yield Paragraph(child, parent)
        elif child.tag == qn("w:tbl"):
            yield Table(child, parent)


from docx.table import Table
for block in iter_block_items(doc):
    if isinstance(block, Table):
        print("[TABLE]")
        for row in block.rows:
            cells = []
            for c in row.cells:
                cells.append(c.text.replace("\n", " ").strip())
            print(" | ".join(cells))
        print("[/TABLE]")
    else:
        t = block.text.strip()
        if t:
            style = block.style.name if block.style is not None else ""
            print(f"[{style}] {t}")
