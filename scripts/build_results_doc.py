# -*- coding: utf-8 -*-
"""把《实验结果与分析》Markdown 转为 Word，并在文末附图。"""
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import md_to_docx as M

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(BASE, "docs", "实验结果与分析.md")
DST = os.path.join(BASE, "docs", "实验结果与分析.docx")
FIG = os.path.join(BASE, "outputs", "experiments", "figures")

FIGURES = [
    ("fig3-1_类别分布.png", "图 3-1  NSL-KDD 训练集与测试集类别分布"),
    ("fig4-1_二分类模型对比.png", "图 4-1  二分类各模型准确率与宏平均 F1"),
    ("fig4-2_五分类模型对比.png", "图 4-2  五分类各模型准确率与宏平均 F1"),
    ("fig4-3_五分类混淆矩阵.png", "图 4-3  五分类混淆矩阵"),
    ("fig4-4_不平衡处理对比.png", "图 4-4  不平衡处理方案对比"),
    ("fig4-5_特征重要性.png", "图 4-5  随机森林特征重要性 Top 20"),
]


def build():
    M.SRC = SRC
    M.DST = DST
    M.build()  # 复用已有的 Markdown→Word 排版器

    doc = Document(DST)
    doc.add_page_break()

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("附：实验图表")
    M.set_run_font(r, cn="黑体", size=15, bold=True, color=M.ACCENT)

    for fname, caption in FIGURES:
        path = os.path.join(FIG, fname)
        if not os.path.exists(path):
            print("missing figure:", fname)
            continue
        pic_p = doc.add_paragraph()
        pic_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pic_p.paragraph_format.space_before = Pt(8)
        pic_p.paragraph_format.space_after = Pt(2)
        run = pic_p.add_run()
        run.add_picture(path, width=Cm(14.5))

        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_after = Pt(10)
        rc = cap.add_run(caption)
        M.set_run_font(rc, cn="宋体", size=10.5)

    doc.save(DST)
    print("saved:", DST)
    print("figures embedded:", sum(1 for f, _ in FIGURES if os.path.exists(os.path.join(FIG, f))))


if __name__ == "__main__":
    build()
