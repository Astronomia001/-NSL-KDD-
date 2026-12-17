# -*- coding: utf-8 -*-
"""文档与结果自检：核对图表编号、引用、关键数字、残留内容、被引用文件是否存在。"""
import os
import re
import sys

import pandas as pd
from docx import Document

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errors, warnings_ = [], []


def ok(cond, msg, err=True):
    if not cond:
        (errors if err else warnings_).append(msg)
    print(("  [OK]   " if cond else ("  [FAIL] " if err else "  [WARN] ")) + msg)


def doc_text(path):
    d = Document(path)
    parts = [p.text for p in d.paragraphs]
    for t in d.tables:
        for row in t.rows:
            for c in row.cells:
                parts.extend(p.text for p in c.paragraphs)
    return "\n".join(parts), d


print("===== 1. 说明书第 1—5 章 =====")
thesis = os.path.join(ROOT, "docs", "毕业设计说明书_第1-5章_初稿.docx")
text, d = doc_text(thesis)
for h in ["1  引言", "2  主要理论与技术方案选择", "3  NSL-KDD 数据集分析与预处理",
          "4  检测模型设计与性能分析", "5  检测系统设计与实现", "参考文献"]:
    ok(h in text, f"包含章节/标题：{h}")

caps = set()
for p in d.paragraphs:
    m = re.match(r"^(图|表)\s?(\d+-\d+[a-z]?)\s+(.*)$", p.text.strip())
    if m and p.alignment is not None and len(p.text.strip()) < 60:
        caps.add(m.group(1) + m.group(2))
missing = []
ref_pairs = re.findall(r"(图|表)\s?(\d+-\d+[a-z]?)", text)
for kind, num in ref_pairs:
    key = kind + num
    if key not in caps:
        missing.append(key)
ok(not missing, f"图表引用均有对应题注（正文引用 {len(set(ref_pairs))} 项）"
   + ("" if not missing else f"，缺失：{sorted(set(missing))}"))

for key in ["0.8092", "0.7824", "0.5680", "0.3134", "0.5766", "0.5410", "0.5947"]:
    ok(key in text, f"关键数字出现：{key}")

bad_sentences = ["梯度提升树（0.5331）", "准确率 0.7597、宏平均 F1 0.5331"]
ok(not any(b in text for b in bad_sentences), "未出现子集模型数值误用作全量模型的表述")

ok("XXXXXXXX" not in text and "******" not in text, "无模板占位文字残留")
ok(len(d.inline_shapes) >= 17, f"嵌入图片数量：{len(d.inline_shapes)}")
for key in ["系统总体架构", "系统用例图", "检测业务流程时序图", "检测系统 E-R 图",
            "检测页界面", "数据导入页界面", "模型管理页界面"]:
    ok(key in text, f"第 5 章含图/内容：{key}")

print("\n===== 2. 过程材料 =====")
import glob
for prefix, label in [("1_", "任务书"), ("2_", "开题报告")]:
    cands = glob.glob(os.path.join(ROOT, "docs", "过程材料", prefix + "*.docx"))
    if not cands:
        ok(False, f"{label} 文件存在")
        continue
    fname = os.path.basename(cands[0])
    t, _ = doc_text(cands[0])
    ok("毕业设计" in t, f"{fname} 文档标题正确")
    ok("指导教师" in t, f"{fname} 含指导教师栏")
    ok("NSL-KDD" in t and "网络异常流量检测" in t, f"{fname} 题目/内容正确")
    ok("XXXXXXXX" not in t and "******" not in t, f"{fname} 无模板占位符残留")

print("\n===== 3. 实验结果与分析 =====")
md_path = os.path.join(ROOT, "docs", "实验结果与分析.md")
md = open(md_path, encoding="utf-8").read()
ok("梯度提升树** 的表现最好" in md, "二分类段落无重复表述")
ok("表4-3a" in md and "表4-3b" in md, "含表 4-3a 与表 4-3b")
ok("0.3134" in md and "0.0448" in md, "稀有类指标数字一致")
with open(os.path.join(ROOT, "outputs", "experiments", "results.json"), encoding="utf-8") as f:
    import json
    res = json.load(f)
gb = [r for r in res["multi"] if r["model"] == "梯度提升树" and r["n_train"] > 20000][0]
ok(f"{gb['accuracy']:.4f}" in md and f"{gb['f1_macro']:.4f}" in md,
   "五分类 GBDT 数字与 results.json 一致")
dfc = pd.read_csv(os.path.join(ROOT, "outputs", "experiments", "feature_count.csv"), encoding="utf-8-sig")
ok(len(dfc) == 8 and int(dfc.iloc[-1]["k"]) == 40, "特征数实验 8 组且 k=40 存在")
# 校验 4.5 文本引用的数值来自 CSV
for key in [f"{dfc.iloc[0]['accuracy']:.4f}", f"{dfc[dfc.k == 35].iloc[0]['f1_macro']:.4f}",
            f"{dfc.iloc[-1]['f1_macro']:.4f}"]:
    ok(key in text, f"说明书 4.5 引用特征数实验数值：{key}")

print("\n===== 4. 执行手册中引用的文件存在 =====")
hand = open(os.path.join(ROOT, "docs", "毕业设计执行手册_2027届.md"), encoding="utf-8").read()
paths = re.findall(r"`((?:docs|outputs|scripts|app|data)/[^`]+)`", hand)
missing_files = []
for p in paths:
    target = os.path.join(ROOT, p)
    if not os.path.exists(target):
        missing_files.append(p)
ok(not missing_files, f"手册引用的 {len(paths)} 个路径均存在" +
   ("" if not missing_files else f"，缺失：{missing_files}"))

print("\n===== 5. 系统与数据文件 =====")
for p in ["outputs/experiments/model_final.joblib", "outputs/experiments/model_rf_multi.joblib",
          "outputs/experiments/results.json", "outputs/experiments/figures/fig4-6_特征数-性能.png",
          "data/raw/KDDTrain+.txt", "data/raw/KDDTest+.txt"]:
    ok(os.path.exists(os.path.join(ROOT, p)), f"存在：{p}")

print("\n===== 结果 =====")
print(f"错误 {len(errors)} 条，警告 {len(warnings_)} 条")
if errors:
    for e in errors:
        print("  FAIL:", e)
if warnings_:
    for w in warnings_:
        print("  WARN:", w)
sys.exit(1 if errors else 0)
