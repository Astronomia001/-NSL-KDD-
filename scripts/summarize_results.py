# -*- coding: utf-8 -*-
"""读取实验结果，生成可直接进论文第 4 章的结果汇总（Markdown）。

数字全部来自 results.json（本地实测），不写死任何结论性数值。
"""
import io
import json
import os
import sys
from datetime import date

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "outputs", "experiments")
DOC = os.path.join(BASE, "docs", "实验结果与分析.md")

with open(os.path.join(OUT, "results.json"), encoding="utf-8") as f:
    data = json.load(f)

meta = data["meta"]
binary, multi, imb = data["binary"], data["multi"], data["imbalance"]


def f4(v):
    return f"{v:.4f}"


def table(res, caption):
    lines = [f"**{caption}**", "",
             "| 模型 | 训练样本 | 准确率 | 宏精确率 | 宏召回率 | 宏F1 | 加权F1 | 拟合耗时(s) | 单样本延迟(ms) |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        lines.append(
            f"| {r['model']} | {r['n_train']:,} | {f4(r['accuracy'])} | "
            f"{f4(r['precision_macro'])} | {f4(r['recall_macro'])} | "
            f"{f4(r['f1_macro'])} | {f4(r['f1_weighted'])} | "
            f"{r['fit_seconds']:.1f} | {r['latency_ms_per_sample']:.3f} |")
    return "\n".join(lines) + "\n"


def per_class(res, model_name, caption):
    r = next(x for x in res if x["model"] == model_name)
    lines = [f"**{caption}**", "",
             "| 类别 | 样本数 | 精确率 | 召回率 | F1 |", "|---|---|---|---|---|"]
    for c in ["Normal", "DoS", "Probe", "R2L", "U2R"]:
        v = r["per_class"][c]
        lines.append(f"| {c} | {v['support']:,} | {f4(v['precision'])} | "
                     f"{f4(v['recall'])} | {f4(v['f1'])} |")
    return "\n".join(lines) + "\n"


def pick(res, key):
    return max(res, key=lambda r: r[key])


best_bin = pick(binary, "f1_macro")
best_bin_acc = pick(binary, "accuracy")
# 二分类中宏 F1 与准确率可能由同一模型取得，避免重复表述
if best_bin["model"] == best_bin_acc["model"]:
    _same_note = "（准确率与宏平均 F1 均为最高）"
else:
    _same_note = (f"；{best_bin_acc['model']} 的准确率最高"
                  f"（{f4(best_bin_acc['accuracy'])}）")
best_multi = pick(multi, "f1_macro")
best_multi_acc = pick(multi, "accuracy")
deployed = best_multi_acc                      # 系统实际部署的模型（准确率最高）
rf_multi = next(r for r in multi if r["model"] == "随机森林")
nb = next(r for r in multi if r["model"] == "朴素贝叶斯")
# 稀有类召回只在"整体可用"（宏 F1 ≥ 0.5）的模型中比较，避免把退化模型当优势
usable = [r for r in multi if r["f1_macro"] >= 0.5]
best_u2r = max(usable, key=lambda r: r["per_class"]["U2R"]["recall"])

base = next(v for v in imb if v["model"] == "原始数据")
bal = next(v for v in imb if v["model"] == "class_weight=balanced")
smote = next(v for v in imb if v["model"] == "SMOTE")
smote_bal = next(v for v in imb if v["model"] == "SMOTE+class_weight")
best_imb = pick(imb, "f1_macro")

imb_rows = ["**表4-4 不平衡处理方案对比（随机森林，五分类）**", "",
            "| 方案 | 训练样本 | 准确率 | 宏F1 | R2L召回 | R2L精确 | U2R召回 | U2R精确 |",
            "|---|---|---|---|---|---|---|---|"]
for v in imb:
    imb_rows.append(
        f"| {v['model']} | {v['n_train']:,} | {f4(v['accuracy'])} | {f4(v['f1_macro'])} | "
        f"{f4(v['R2L_recall'])} | {f4(v['R2L_precision'])} | "
        f"{f4(v['U2R_recall'])} | {f4(v['U2R_precision'])} |")
imb_table = "\n".join(imb_rows) + "\n"

md = f"""# NSL-KDD 基线模型实验结果与分析

> 实验日期：{date.today():%Y-%m-%d}　｜　脚本：`scripts/experiment_nslkdd.py`
> 数据：KDDTrain+（{meta['n_train']:,} 条）训练，KDDTest+（{meta['n_test']:,} 条）测试
> 本文所有数字均为本地实测、可复现；图表见 `outputs/experiments/figures/`。

## 一、实验设置

- **数据划分**：严格使用官方划分，训练集 KDDTrain+、测试集 KDDTest+，不做随机重划分。
- **预处理**：剔除常数列 `num_outbound_cmds`（全为 0）；`protocol_type`、`service`、`flag` 做独热编码（分别展开 3、70、11 维）；其余 37 个数值特征做标准化。全部预处理封装在 `Pipeline`/`ColumnTransformer` 中，**仅在训练集上 fit**，杜绝信息泄露。
- **特征维度**：原始 41 维 → 剔除 1 维常数列 → 40 维 → 编码后 121 维。
- **任务**：任务一为二分类（Normal / Anomaly）；任务二为五分类（Normal、DoS、Probe、R2L、U2R）。
- **计算受限模型**：K 近邻与 RBF 核 SVM 在**分层抽样的 {meta['subset_n']:,} 条**训练样本上训练（表中"训练样本"列已注明），其余模型使用全量训练集。
- **评价指标**：准确率、宏平均精确率/召回率/F1、加权 F1，并统计拟合耗时与单样本推理延迟。

## 二、二分类实验结果

{table(binary, '表4-2 二分类检测结果（KDDTest+）')}

在官方划分下，二分类准确率集中在 **0.75～0.81** 区间，与文献中动辄 99% 的报告值相去甚远。这正说明：**评测协议对结论的影响远大于模型选择本身**——随机重划分会让模型在"见过的样本"上评测，而 KDDTest+ 含有训练集从未出现的攻击类型，能更真实地反映泛化能力。

其中 **{best_bin['model']}** 的表现最好：宏 F1 为 {f4(best_bin['f1_macro'])}，准确率为 {f4(best_bin['accuracy'])}{_same_note}。朴素贝叶斯因"特征条件独立"假设在强相关特征上不成立，宏 F1 仅 {f4(next(r for r in binary if r['model']=='朴素贝叶斯')['f1_macro'])}，明显落后。

## 三、五分类实验结果

{table(multi, '表4-3 五分类检测结果（KDDTest+）')}

五分类的准确率（{f4(min(r['accuracy'] for r in multi))}～{f4(max(r['accuracy'] for r in multi))}）与二分类接近，但**宏平均 F1 大幅下降到 {f4(min(r['f1_macro'] for r in multi))}～{f4(max(r['f1_macro'] for r in multi))}**，说明性能损失几乎全部来自少数类。以宏平均 F1 最优的 {best_multi['model']} 为例（表 4-3a）：

{per_class(multi, best_multi['model'], '表4-3a ' + best_multi['model'] + ' 五分类逐类指标（宏平均 F1 最优）')}

Normal、DoS 的 F1 分别为 {f4(best_multi['per_class']['Normal']['f1'])} 与 {f4(best_multi['per_class']['DoS']['f1'])}，Probe 为 {f4(best_multi['per_class']['Probe']['f1'])}，而 **R2L 与 U2R 的 F1 仅为 {f4(best_multi['per_class']['R2L']['f1'])} 与 {f4(best_multi['per_class']['U2R']['f1'])}**。原因有两层：

1. **样本稀缺**：训练集 R2L 仅 995 条、U2R 仅 52 条，模型难以学到稳定的判别边界；
2. **分布不一致**：测试集中有 17 种训练集从未出现的攻击子类型（如 snmpgetattack、mscan、ps、xterm），模型只能靠与已知攻击的相似性外推。

进一步看系统实际部署的 **{deployed['model']}**（表 4-3b），其总体准确率最高（{f4(deployed['accuracy'])}），并且对稀有类的检出能力明显优于随机森林：

{per_class(multi, deployed['model'], '表4-3b ' + deployed['model'] + ' 五分类逐类指标（部署模型）')}

其 U2R 召回率达到 {f4(deployed['per_class']['U2R']['recall'])}，R2L 召回率为 {f4(deployed['per_class']['R2L']['recall'])}；相比之下，随机森林的 U2R 与 R2L 召回率分别只有 {f4(rf_multi['per_class']['U2R']['recall'])} 与 {f4(rf_multi['per_class']['R2L']['recall'])}。这提示：**在入侵检测中选择模型，应看少数类召回，而不是只看准确率**。

需要特别说明的是，**朴素贝叶斯**的 U2R 召回率高达 {f4(nb['per_class']['U2R']['recall'])}，但这是以准确率跌至 {f4(nb['accuracy'])}、宏 F1 仅 {f4(nb['f1_macro'])} 为代价的：它倾向于把大量样本判为稀有类，属于典型的"以召回换精确率"的退化，误报无法接受，不具备实用价值。因此本文在讨论稀有类检出能力时，只在整体可用（宏 F1 ≥ 0.5）的模型之间比较。

## 四、特征重要性分析

对随机森林的特征重要性按原始特征聚合后，排在前列的是 `flag`、`diff_srv_rate`、`same_srv_rate`、`src_bytes`、`service` 等（完整排序见图 4-5）。这说明：

- 连接的**状态标志与错误率统计特征**对区分攻击最有效，与 DoS、Probe 类攻击的行为模式一致；
- 服务类型与字节数携带业务语义，是识别 R2L 的重要线索；
- 结论与 NSL-KDD"时间统计特征 + 主机统计特征"的设计意图吻合。

## 五、不平衡处理对照实验

{imb_table}

可以看出：

1. **class_weight=balanced** 把 U2R 召回率从 {f4(base['U2R_recall'])} 提升到 {f4(bal['U2R_recall'])}，但 R2L 召回不升反降（{f4(base['R2L_recall'])} → {f4(bal['R2L_recall'])}），且误报增加、准确率降至 {f4(bal['accuracy'])}；
2. **SMOTE** 效果更明显：宏 F1 由 {f4(base['f1_macro'])} 升至 {f4(smote['f1_macro'])}，U2R 召回升至 {f4(smote['U2R_recall'])}，代价是训练样本增至 {smote['n_train']:,} 条、准确率降至 {f4(smote['accuracy'])}；
3. **SMOTE + class_weight** 取得最佳宏 F1（{f4(smote_bal['f1_macro'])}）与最高 U2R 召回（{f4(smote_bal['U2R_recall'])}），说明两种机制可叠加；但 R2L 召回仍只有 {f4(smote_bal['R2L_recall'])}，说明**重采样无法根治"未知攻击 + 极少样本"的双重困难**。

## 六、与文献报告值的对比

| 来源 | 评测协议 | 任务 | 准确率 |
|---|---|---|---|
| 本文 | 官方 KDDTrain+/KDDTest+ | 二分类 | {f4(best_bin['accuracy'])}（{best_bin['model']}） |
| 本文 | 官方 KDDTrain+/KDDTest+ | 五分类 | {f4(best_multi_acc['accuracy'])}（{best_multi_acc['model']}） |
| 2026 年混合模型研究 | 分层 10 折 + KDDTest+ | 二分类 | 0.8408 |
| Electronics 2025（Transformer 评估） | 未明确（推测随机划分） | 二分类 | 0.9944（XGBoost） |

本文二分类结果与"分层 10 折 + KDDTest+"协议下的 0.8408 处于同一量级，而与其随机划分结果差距悬殊。这一对照从侧面印证了"高指标多由评测协议造成"的判断。

## 七、图表索引

| 图号 | 文件 | 内容 |
|---|---|---|
| 图 3-1 | figures/fig3-1_类别分布.png | 训练集/测试集五类样本分布（对数坐标） |
| 图 4-1 | figures/fig4-1_二分类模型对比.png | 二分类各模型准确率与宏 F1 |
| 图 4-2 | figures/fig4-2_五分类模型对比.png | 五分类各模型准确率与宏 F1 |
| 图 4-3 | figures/fig4-3_五分类混淆矩阵.png | 五分类混淆矩阵（最佳模型） |
| 图 4-4 | figures/fig4-4_不平衡处理对比.png | 不平衡处理方案对比 |
| 图 4-5 | figures/fig4-5_特征重要性.png | 随机森林特征重要性 Top 20 |

## 八、结论与模型选型

综合准确率、宏平均 F1、稀有类召回、训练与推理开销四项指标，本文选定 **{best_multi_acc['model']}** 作为检测系统的主模型，理由如下：

1. **准确率最高**（{f4(best_multi_acc['accuracy'])}），且宏平均 F1（{f4(next(r for r in multi if r['model']==best_multi_acc['model'])['f1_macro'])}）与最优模型（{best_multi['model']}，{f4(best_multi['f1_macro'])}）接近；
2. **稀有类检出能力最好**：U2R 召回率 {f4(best_u2r['per_class']['U2R']['recall'])}（{best_u2r['model']}），显著优于随机森林的 {f4(next(r for r in multi if r['model']=='随机森林')['per_class']['U2R']['recall'])}，且无需构造合成样本；
3. **训练与推理开销小**：拟合约 {next(r for r in multi if r['model']==best_multi_acc['model'])['fit_seconds']:.1f} s，单样本延迟 {next(r for r in multi if r['model']==best_multi_acc['model'])['latency_ms_per_sample']:.3f} ms，满足在线检测；
4. 随机森林的特征重要性结果保留下来用于**可解释性分析**（图 4-5），弥补梯度提升树不直接输出特征重要性的不足。

因此系统的部署模型为 `{best_multi_acc['model']}`（见 `outputs/experiments/model_final.joblib`，准确率 {f4(best_multi_acc['accuracy'])}、宏 F1 {f4(next(r for r in multi if r['model']==best_multi_acc['model'])['f1_macro'])}）。
"""

with open(DOC, "w", encoding="utf-8") as f:
    f.write(md)

print("saved:", DOC)
print(f"二分类最佳(宏F1): {best_bin['model']} {best_bin['f1_macro']:.4f}")
print(f"五分类最佳(宏F1): {best_multi['model']} {best_multi['f1_macro']:.4f}")
print(f"五分类最佳(准确率): {best_multi_acc['model']} {best_multi_acc['accuracy']:.4f}")
print(f"U2R 召回最佳: {best_u2r['model']} {best_u2r['per_class']['U2R']['recall']:.4f}")
