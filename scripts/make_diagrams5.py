# -*- coding: utf-8 -*-
"""生成第 5 章设计图：系统总体架构、用例图、时序图、E-R 图。"""
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, FancyArrowPatch, FancyBboxPatch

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


def box(ax, x, y, w, h, text, fc=BLUE, fs=9, bold=False):
    p = FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                       boxstyle="round,pad=0.02,rounding_size=0.05",
                       linewidth=1.0, edgecolor="#44546A", facecolor=fc)
    ax.add_patch(p)
    ax.text(x, y, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", color="#1F2933", linespacing=1.35)
    return p


def arrow(ax, x1, y1, x2, y2, color="#44546A", style="-|>", lw=1.0):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style,
                                 mutation_scale=11, linewidth=lw, color=color,
                                 shrinkA=2, shrinkB=2))


def fig_architecture():
    fig, ax = plt.subplots(figsize=(10.2, 6.4))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 8.2)
    ax.axis("off")

    def row(items, y, cols, fc, fs=7.6, w=2.0, left=2.7, right=13.4):
        n = len(items)
        rows = (n + cols - 1) // cols
        if rows == 1:
            gap = (right - left - n * w) / max(n - 1, 1)
            xs = [left + w / 2 + i * (w + gap) for i in range(n)]
            ys = [y] * n
        else:
            w2 = (right - left - (cols - 1) * 0.22) / cols
            xs = [left + w2 / 2 + (i % cols) * (w2 + 0.22) for i in range(n)]
            ys = [y + 0.24 - (i // cols) * 0.5 for i in range(n)]
            w = w2
        for x, yy, it in zip(xs, ys, items):
            box(ax, x, yy, w, 0.4, it, fc=fc, fs=fs)

    layers = [
        (6.9, "展示层", ORANGE, ["检测页", "数据导入页", "模型管理页"], 3, 8.4),
        (5.1, "接口层", BLUE,
         ["/api/sample", "/api/detect", "/api/detect/csv", "/api/csv/preview",
          "/api/models", "/api/models/active", "/api/records", "/api/stats"], 4, 7.0),
        (3.2, "业务层", GREEN,
         ["样本载入", "预测服务", "模型加载与切换", "CSV 解析与校验", "记录与统计"], 5, 7.6),
        (1.3, "数据层", GRAY,
         ["model_final.joblib", "model_rf_multi.joblib", "active_model.json",
          "detections.db", "KDDTest+ 样本库"], 5, 6.9),
    ]
    for y, name, color, items, cols, fs in layers:
        box(ax, 1.15, y, 1.55, 0.9, name, fc="#44546A", fs=10, bold=True)
        ax.texts[-1].set_color("white")
        row(items, y, cols, color, fs=fs)
    # 层间双向箭头（在左侧标签上方）
    for y1, y2 in [(6.9, 5.1), (5.1, 3.2), (3.2, 1.3)]:
        arrow(ax, 1.15, y1 - 0.47, 1.15, y2 + 0.47, color="#8A94A6", style="<|-|>")
    ax.text(7.5, 0.35, "展示层仅通过 HTTP 接口与后端交互；数据层不直接向前端暴露",
            ha="center", fontsize=8.4, color="#55606B")
    fig.tight_layout()
    path = os.path.join(OUT, "fig5-1_系统总体架构.png")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print("saved", path)


def stick_actor(ax, x, y, label):
    ax.plot([x], [y + 0.45], marker="o", markersize=8, color="#1F2933")
    ax.plot([x, x], [y + 0.32, y - 0.1], color="#1F2933", lw=1.2)
    ax.plot([x - 0.25, x + 0.25], [y + 0.18, y + 0.18], color="#1F2933", lw=1.2)
    ax.plot([x, x - 0.2], [y - 0.1, y - 0.42], color="#1F2933", lw=1.2)
    ax.plot([x, x + 0.2], [y - 0.1, y - 0.42], color="#1F2933", lw=1.2)
    ax.text(x, y - 0.62, label, ha="center", va="top", fontsize=9.5, fontweight="bold")


def fig_usecase():
    fig, ax = plt.subplots(figsize=(9.2, 5.6))
    ax.set_xlim(0, 12.4)
    ax.set_ylim(0, 7)
    ax.axis("off")

    ax.add_patch(FancyBboxPatch((2.9, 0.5), 7.2, 5.9,
                                boxstyle="round,pad=0.05", fill=False,
                                linewidth=1.2, edgecolor="#44546A"))
    ax.text(6.5, 6.05, "网络异常流量检测系统", ha="center", fontsize=10,
            fontweight="bold")

    user_uses = [
        (5.35, "载入测试集样本"), (4.65, "单条流量检测"),
        (3.95, "批量 CSV 检测"), (3.25, "CSV 解析与预览"),
        (2.55, "查看检测记录"), (1.85, "查看统计看板"),
    ]
    admin_uses = [(5.0, "查看模型列表"), (4.15, "切换当前模型")]
    for y, t in user_uses:
        ax.add_patch(Ellipse((4.95, y), 3.5, 0.56, facecolor=BLUE,
                             edgecolor="#44546A", lw=1.0))
        ax.text(4.95, y, t, ha="center", va="center", fontsize=9)
    for y, t in admin_uses:
        ax.add_patch(Ellipse((8.55, y), 2.35, 0.56, facecolor=GREEN,
                             edgecolor="#44546A", lw=1.0))
        ax.text(8.55, y, t, ha="center", va="center", fontsize=9)

    stick_actor(ax, 1.25, 3.6, "检测分析人员")
    stick_actor(ax, 11.35, 3.6, "系统管理员")
    for y, _ in user_uses:
        arrow(ax, 1.75, 3.4, 3.2, y, style="-", lw=0.8, color="#8A94A6")
    for y, _ in admin_uses:
        arrow(ax, 10.85, 3.4, 9.72, y, style="-", lw=0.8, color="#8A94A6")
    fig.tight_layout()
    path = os.path.join(OUT, "fig5-2_系统用例图.png")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print("saved", path)


def fig_sequence():
    fig, ax = plt.subplots(figsize=(9.6, 6.6))
    ax.set_xlim(0, 12.2)
    ax.set_ylim(0, 8.8)
    ax.axis("off")
    actors = [("用户", 1.0), ("前端页面", 3.5), ("FastAPI 接口", 6.1),
              ("模型服务", 8.7), ("SQLite 数据库", 11.2)]
    for name, x in actors:
        box(ax, x, 8.2, 1.95, 0.55, name, fc=ORANGE, fs=8.8)
        ax.plot([x, x], [0.7, 7.9], color="#AAB2BD", lw=0.9, ls="--")

    msgs = [
        (1.0, 3.5, 7.55, "1. 选择样本 / 上传 CSV"),
        (3.5, 6.1, 7.15, "2. GET /api/sample 或 POST /api/detect"),
        (6.1, 8.7, 6.75, "3. 读取当前模型并预测"),
        (8.7, 6.1, 6.35, "4. 返回类别与概率分布"),
        (6.1, 11.2, 5.95, "5. 写入检测记录（含模型名）"),
        (11.2, 6.1, 5.55, "6. 写入成功"),
        (6.1, 3.5, 5.15, "7. 返回 JSON 结果"),
        (3.5, 1.0, 4.75, "8. 渲染判定、概率条与记录"),
        (1.0, 3.5, 4.25, "9. 查看记录 / 统计看板"),
        (3.5, 6.1, 3.85, "10. GET /api/stats 或 /api/records"),
        (6.1, 11.2, 3.45, "11. 查询 detections 表"),
        (11.2, 6.1, 3.05, "12. 返回汇总与趋势"),
        (6.1, 3.5, 2.65, "13. 返回 JSON"),
        (3.5, 1.0, 2.25, "14. 更新看板"),
    ]
    for x1, x2, y, text in msgs:
        arrow(ax, x1, y, x2, y, lw=0.9)
        ax.text((x1 + x2) / 2, y + 0.07, text, ha="center", va="bottom",
                fontsize=7.4, color="#1F2933")
    ax.text(6.1, 1.15,
            "说明：单条检测与批量检测共用同一预测服务；模型与预处理封装在同一 Pipeline 中，保证在线与离线一致。",
            ha="center", fontsize=7.8, color="#55606B")
    fig.tight_layout()
    path = os.path.join(OUT, "fig5-3_检测业务流程时序图.png")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print("saved", path)


def fig_er():
    fig, ax = plt.subplots(figsize=(10.4, 5.6))
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 7.0)
    ax.axis("off")

    def entity(x, y, w, h, title, fields, fc=BLUE):
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                    boxstyle="round,pad=0.02", facecolor="white",
                                    edgecolor="#44546A", linewidth=1.1,
                                    zorder=2))
        ax.add_patch(FancyBboxPatch((x - w / 2, y + h / 2 - 0.5), w, 0.5,
                                    boxstyle="round,pad=0.02", facecolor=fc,
                                    edgecolor="#44546A", linewidth=1.1,
                                    zorder=3))
        ax.text(x, y + h / 2 - 0.25, title, ha="center", va="center",
                fontsize=9.5, fontweight="bold", zorder=4)
        for i, f in enumerate(fields):
            ax.text(x - w / 2 + 0.16, y + h / 2 - 0.82 - i * 0.37, f,
                    ha="left", va="center", fontsize=7.8, color="#1F2933", zorder=4)

    entity(2.4, 3.4, 3.5, 2.7, "模型 Model", [
        "PK 模型标识（gbdt / rf）",
        "模型名称",
        "模型文件（joblib）",
        "五分类准确率 / 宏平均 F1",
    ], fc=GREEN)
    entity(9.9, 3.4, 5.4, 4.2, "检测记录 Detection", [
        "PK id（自增主键）",
        "created_at 创建时间",
        "source 来源（manual / batch）",
        "category 判定类别",
        "confidence 置信度",
        "is_attack 是否攻击（0/1）",
        "true_label 真实标签（可空）",
        "model 模型名称",
        "detail 概率分布 JSON",
    ], fc=BLUE)

    diamond = plt.Polygon([[5.75, 4.15], [6.8, 3.4], [5.75, 2.65], [4.7, 3.4]],
                          closed=True, facecolor=ORANGE, edgecolor="#44546A",
                          lw=1.0, zorder=4)
    ax.add_patch(diamond)
    ax.text(5.75, 3.4, "产生", ha="center", va="center", fontsize=9, zorder=5)
    ax.plot([4.15, 4.7], [3.4, 3.4], color="#44546A", lw=1.0)
    ax.plot([6.8, 7.2], [3.4, 3.4], color="#44546A", lw=1.0)
    ax.text(4.4, 3.55, "1", fontsize=9)
    ax.text(7.0, 3.55, "N", fontsize=9)
    ax.text(6.5, 0.55,
            "说明：模型以文件 + 元数据形式保存，检测记录通过 model 字段记录产生该记录的模型；"
            "旧记录该字段为空。",
            ha="center", fontsize=7.8, color="#55606B")
    fig.tight_layout()
    path = os.path.join(OUT, "fig5-4_数据库ER图.png")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print("saved", path)


if __name__ == "__main__":
    fig_architecture()
    fig_usecase()
    fig_sequence()
    fig_er()
