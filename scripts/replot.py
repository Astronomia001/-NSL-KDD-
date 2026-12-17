# -*- coding: utf-8 -*-
"""重绘图表：对比图区分全量/子集模型；混淆矩阵改用实际部署模型（梯度提升树）。"""
import io
import json
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "8")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from experiment_nslkdd import CATEGORY_MAP, FEATURES, load

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "outputs", "experiments")
FIG = os.path.join(OUT, "figures")

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Heiti SC", "Songti SC",
                                        "Arial Unicode MS", "DengXian"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 150

with open(os.path.join(OUT, "results.json"), encoding="utf-8") as f:
    data = json.load(f)


def label(r):
    base = r["model"]
    return base + "（子集）" if r["n_train"] == 20000 else base


def plot_comparison(res, fname, title):
    names = [label(r) for r in res]
    acc = [r["accuracy"] for r in res]
    fm = [r["f1_macro"] for r in res]
    x = np.arange(len(names))
    w = 0.38
    fig, ax = plt.subplots(figsize=(9.2, 4.2))
    ax.bar(x - w / 2, acc, w, label="准确率 Accuracy", color="#4C72B0")
    ax.bar(x + w / 2, fm, w, label="宏平均 F1", color="#55A868")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=22, ha="right", fontsize=8.5)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("指标值")
    ax.set_title(title)
    for i, (a, f) in enumerate(zip(acc, fm)):
        ax.annotate(f"{a:.3f}", (i - w / 2, a), ha="center", va="bottom", fontsize=7)
        ax.annotate(f"{f:.3f}", (i + w / 2, f), ha="center", va="bottom", fontsize=7)
    ax.legend(loc="lower right")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, fname))
    plt.close(fig)


plot_comparison(data["binary"], "fig4-1_二分类模型对比.png",
                "二分类：各模型准确率与宏平均 F1（括号内为 2 万条子集训练）")
plot_comparison(data["multi"], "fig4-2_五分类模型对比.png",
                "五分类：各模型准确率与宏平均 F1（括号内为 2 万条子集训练）")

# 混淆矩阵：部署模型（梯度提升树）
model = joblib.load(os.path.join(OUT, "model_final.joblib"))
test = load("KDDTest+.txt")
pred = model.predict(test[FEATURES])
names = [k for k, _ in sorted(CATEGORY_MAP.items(), key=lambda x: x[1])]
from sklearn.metrics import confusion_matrix

cm = confusion_matrix(test["y_multi"].values, pred, labels=list(range(len(names))))
cm_norm = cm / cm.sum(axis=1, keepdims=True)

fig, ax = plt.subplots(figsize=(5.6, 4.8))
im = ax.imshow(cm, cmap="Blues")
ax.set_xticks(range(len(names)))
ax.set_yticks(range(len(names)))
ax.set_xticklabels(names, rotation=20)
ax.set_yticklabels(names)
ax.set_xlabel("预测类别")
ax.set_ylabel("真实类别")
ax.set_title("五分类混淆矩阵（梯度提升树）")
for i in range(len(names)):
    for j in range(len(names)):
        ax.text(j, i, f"{cm[i, j]}\n({cm_norm[i, j]*100:.1f}%)", ha="center", va="center",
                fontsize=7.5, color="white" if cm[i, j] > cm.max() / 2 else "black")
fig.colorbar(im, ax=ax, fraction=0.046)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig4-3_五分类混淆矩阵.png"))
plt.close(fig)

# 不平衡对比图
df = pd.read_csv(os.path.join(OUT, "results_imbalance.csv"))
fig, ax = plt.subplots(figsize=(7.8, 3.9))
x = np.arange(len(df))
w = 0.26
ax.bar(x - w, df["宏平均F1"], w, label="宏平均 F1", color="#4C72B0")
ax.bar(x, df["准确率"], w, label="准确率", color="#8172B3")
ax.bar(x + w, df["U2R召回"], w, label="U2R 召回率", color="#C44E52")
ax.set_xticks(x)
ax.set_xticklabels(df["方案"], fontsize=9)
ax.set_ylim(0, 1.05)
ax.set_title("不平衡处理方案对比（随机森林，五分类）")
ax.legend()
ax.grid(axis="y", alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig4-4_不平衡处理对比.png"))
plt.close(fig)

print("replotted ok")
print("GBDT 五分类混淆矩阵对角占比:", np.round(np.diag(cm_norm), 4).tolist())
