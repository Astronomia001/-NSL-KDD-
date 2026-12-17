# -*- coding: utf-8 -*-
"""生成毕业设计说明书所需的示意图（图2-1、图2-2、图3-1）。"""
import io
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "outputs", "figures")
os.makedirs(OUT, exist_ok=True)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Heiti SC", "Songti SC",
                                        "Arial Unicode MS"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 200

BLUE = "#DCE6F1"
GREEN = "#DFF0DC"
ORANGE = "#FCE4D6"
GRAY = "#EDEDED"


def box(ax, x, y, w, h, text, fc=BLUE, fs=9.5, bold=False):
    p = FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                       boxstyle="round,pad=0.02,rounding_size=0.06",
                       linewidth=1.0, edgecolor="#44546A", facecolor=fc)
    ax.add_patch(p)
    ax.text(x, y, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", color="#1F2933")


def arrow(ax, x1, y1, x2, y2, style="-|>"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style,
                                 mutation_scale=11, linewidth=1.0,
                                 color="#44546A", shrinkA=2, shrinkB=2))


def fig_ids_taxonomy():
    fig, ax = plt.subplots(figsize=(8.2, 4.4))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")

    box(ax, 5, 5.2, 2.6, 0.75, "入侵检测系统", fc=ORANGE, fs=11, bold=True)

    box(ax, 2.6, 3.55, 2.2, 0.65, "按数据来源", fc=GRAY, fs=10)
    box(ax, 7.4, 3.55, 2.2, 0.65, "按检测原理", fc=GRAY, fs=10)
    arrow(ax, 4.4, 4.82, 2.9, 3.88)
    arrow(ax, 5.6, 4.82, 7.1, 3.88)

    box(ax, 1.5, 1.9, 2.0, 0.7, "主机型 IDS", fc=BLUE)
    box(ax, 3.9, 1.9, 2.0, 0.7, "网络型 IDS", fc=BLUE)
    box(ax, 6.3, 1.9, 2.0, 0.7, "误用检测", fc=BLUE)
    box(ax, 8.7, 1.9, 2.0, 0.7, "异常检测", fc=BLUE)
    for x in (1.5, 3.9):
        arrow(ax, 2.6, 3.22, x, 2.26)
    for x in (6.3, 8.7):
        arrow(ax, 7.4, 3.22, x, 2.26)

    ax.text(3.0, 0.95, "分析主机日志、系统调用等", ha="center", fontsize=8.2, color="#55606B")
    ax.text(7.6, 0.95, "特征匹配 / 行为建模", ha="center", fontsize=8.2, color="#55606B")
    ax.text(5, 0.35, "本设计：网络型 + 以误用检测为主的监督式分类",
            ha="center", fontsize=8.8, color="#8B2500")

    fig.tight_layout()
    path = os.path.join(OUT, "fig2-1_入侵检测系统分类.png")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print("saved", path)


def fig_technical_route():
    steps = ["数据准备\nKDDTrain+/KDDTest+", "预处理与\n特征工程", "模型训练\n与调优",
             "模型评估\n与选型", "模型服务\n封装", "检测系统\n可视化"]
    fig, ax = plt.subplots(figsize=(10, 2.6))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 3)
    ax.axis("off")
    w, h = 1.72, 0.95
    xs = [0.95 + i * 2.0 for i in range(6)]
    for i, (x, s) in enumerate(zip(xs, steps)):
        box(ax, x, 1.75, w, h, s, fc=GREEN if i % 2 == 0 else BLUE, fs=8.6)
        if i < len(xs) - 1:
            arrow(ax, x + w / 2 + 0.03, 1.75, xs[i + 1] - w / 2 - 0.03, 1.75)
    ax.text(6, 0.55, "全流程封装于 Pipeline，预处理仅用训练集拟合，重采样仅在训练集内部进行",
            ha="center", fontsize=8.4, color="#55606B")
    fig.tight_layout()
    path = os.path.join(OUT, "fig2-2_总体技术路线.png")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print("saved", path)


def fig_preprocess():
    steps = ["原始数据\n（43 列）", "攻击类型\n映射为五类", "剔除常数列\nnum_outbound_cmds",
             "类别特征\n独热编码", "数值特征\n标准化", "训练集内部\nSMOTE 重采样"]
    fig, ax = plt.subplots(figsize=(10, 3.0))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 3.4)
    ax.axis("off")
    w, h = 1.66, 1.0
    xs = [0.95 + i * 2.0 for i in range(6)]
    for i, (x, s) in enumerate(zip(xs, steps)):
        box(ax, x, 1.95, w, h, s, fc=ORANGE if i >= 5 else BLUE, fs=8.4)
        if i < len(xs) - 1:
            arrow(ax, x + w / 2 + 0.03, 1.95, xs[i + 1] - w / 2 - 0.03, 1.95)
    ax.text(6, 0.75, "41 维 → 剔除 1 维常数列 → 40 维 → 编码后 121 维；"
                     "标准化与重采样均只在训练集上拟合",
            ha="center", fontsize=8.4, color="#55606B")
    fig.tight_layout()
    path = os.path.join(OUT, "fig3-1_数据预处理流程.png")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print("saved", path)


if __name__ == "__main__":
    fig_ids_taxonomy()
    fig_technical_route()
    fig_preprocess()
