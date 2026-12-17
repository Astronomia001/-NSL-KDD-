# -*- coding: utf-8 -*-
"""NSL-KDD 网络异常流量检测：基线模型对比实验。

实验协议（写论文时照此说明）：
- 严格使用官方划分：KDDTrain+ 训练，KDDTest+ 测试，不做随机重划分；
- 预处理（独热编码、标准化）全部封装在 Pipeline 中，仅用训练集 fit，避免信息泄露；
- 剔除常数列 num_outbound_cmds；
- 任务一：二分类（Normal / Anomaly）；任务二：五分类（Normal/DoS/Probe/R2L/U2R）；
- 计算开销大的 KNN、RBF-SVM 在分层抽样的 20,000 条训练样本上训练（表中标注样本数）；
- 不平衡处理对照：原始 / class_weight=balanced / SMOTE / SMOTE+class_weight（仅随机森林、五分类）。
"""
import io
import json
import os
import sys
import time
import warnings
from collections import OrderedDict

# 限制 BLAS/OpenMP 线程数，避免 125k 样本上线程争用导致训练卡顿
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
           "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "8")

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (ExtraTreesClassifier, HistGradientBoostingClassifier,
                              RandomForestClassifier)
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             f1_score, precision_score, recall_score)
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

warnings.filterwarnings("ignore")
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(BASE, "data", "raw")
OUT = os.path.join(BASE, "outputs", "experiments")
FIG = os.path.join(OUT, "figures")
os.makedirs(FIG, exist_ok=True)

RNG = 42
SUBSET_N = 20000
T0 = time.time()

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Heiti SC", "Songti SC",
                                        "Arial Unicode MS", "DengXian"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 150

COLS = [
    "duration", "protocol_type", "service", "flag", "src_bytes", "dst_bytes",
    "land", "wrong_fragment", "urgent", "hot", "num_failed_logins", "logged_in",
    "num_compromised", "root_shell", "su_attempted", "num_root",
    "num_file_creations", "num_shells", "num_access_files", "num_outbound_cmds",
    "is_host_login", "is_guest_login", "count", "srv_count", "serror_rate",
    "srv_serror_rate", "rerror_rate", "srv_rerror_rate", "same_srv_rate",
    "diff_srv_rate", "srv_diff_host_rate", "dst_host_count",
    "dst_host_srv_count", "dst_host_same_srv_rate", "dst_host_diff_srv_rate",
    "dst_host_same_src_port_rate", "dst_host_srv_diff_host_rate",
    "dst_host_serror_rate", "dst_host_srv_serror_rate", "dst_host_rerror_rate",
    "dst_host_srv_rerror_rate", "label", "difficulty",
]
CAT_FEATURES = ["protocol_type", "service", "flag"]
DROP_FEATURES = ["num_outbound_cmds"]          # 常数列，全部为 0
NUM_FEATURES = [c for c in COLS[:41] if c not in CAT_FEATURES and c not in DROP_FEATURES]
FEATURES = NUM_FEATURES + CAT_FEATURES

CATEGORY_MAP = OrderedDict([
    ("Normal", 0), ("DoS", 1), ("Probe", 2), ("R2L", 3), ("U2R", 4),
])
CLASS_NAMES = list(CATEGORY_MAP.keys())

DOS = {"back", "land", "neptune", "pod", "smurf", "teardrop", "apache2",
       "udpstorm", "processtable", "worm", "mailbomb"}
PROBE = {"satan", "ipsweep", "nmap", "portsweep", "mscan", "saint"}
R2L = {"guess_passwd", "ftp_write", "imap", "phf", "multihop", "warezmaster",
       "warezclient", "spy", "xlock", "xsnoop", "snmpguess", "snmpgetattack",
       "httptunnel", "sendmail", "named"}
U2R = {"buffer_overflow", "loadmodule", "rootkit", "perl", "sqlattack",
       "xterm", "ps"}

_log = []


def log(msg):
    line = f"[{time.time() - T0:7.1f}s] {msg}"
    print(line, flush=True)
    _log.append(line)


def to_category(attack):
    a = str(attack).strip().lower()
    if a == "normal":
        return "Normal"
    if a in DOS:
        return "DoS"
    if a in PROBE:
        return "Probe"
    if a in R2L:
        return "R2L"
    if a in U2R:
        return "U2R"
    return "Normal"


def load(name):
    df = pd.read_csv(os.path.join(RAW, name), header=None, names=COLS)
    df["category"] = df["label"].map(to_category)
    df["y_multi"] = df["category"].map(CATEGORY_MAP)
    df["y_bin"] = np.where(df["category"] == "Normal", 0, 1)
    return df


def make_preprocessor():
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUM_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT_FEATURES),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )


def make_pipeline(estimator):
    return Pipeline([("prep", make_preprocessor()), ("clf", estimator)])


def evaluate(y_true, y_pred, labels, model_name, task, n_train, fit_s, pred_s):
    acc = accuracy_score(y_true, y_pred)
    p_macro = precision_score(y_true, y_pred, average="macro", zero_division=0)
    r_macro = recall_score(y_true, y_pred, average="macro", zero_division=0)
    f_macro = f1_score(y_true, y_pred, average="macro", zero_division=0)
    f_weight = f1_score(y_true, y_pred, average="weighted", zero_division=0)
    per_class = {}
    for code, name in labels.items():
        mask = y_true == code
        if mask.sum() == 0:
            per_class[name] = {"support": 0, "precision": 0.0, "recall": 0.0, "f1": 0.0}
            continue
        tp = int(((y_pred == code) & (y_true == code)).sum())
        fp = int(((y_pred == code) & (y_true != code)).sum())
        fn = int(((y_pred != code) & (y_true == code)).sum())
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        per_class[name] = {"support": int(mask.sum()), "precision": prec,
                           "recall": rec, "f1": f1}
    return {
        "model": model_name,
        "task": task,
        "n_train": int(n_train),
        "accuracy": acc,
        "precision_macro": p_macro,
        "recall_macro": r_macro,
        "f1_macro": f_macro,
        "f1_weighted": f_weight,
        "fit_seconds": fit_s,
        "predict_seconds": pred_s,
        "latency_ms_per_sample": pred_s / len(y_true) * 1000,
        "per_class": per_class,
    }


def build_models(subset=False):
    m = OrderedDict()
    m["决策树"] = make_pipeline(
        DecisionTreeClassifier(random_state=RNG, min_samples_leaf=2))
    m["随机森林"] = make_pipeline(
        RandomForestClassifier(n_estimators=200, n_jobs=-1, random_state=RNG,
                               min_samples_leaf=1))
    m["极端随机树"] = make_pipeline(
        ExtraTreesClassifier(n_estimators=200, n_jobs=-1, random_state=RNG))
    m["梯度提升树"] = make_pipeline(
        HistGradientBoostingClassifier(random_state=RNG, early_stopping=True,
                                       validation_fraction=0.1))
    m["朴素贝叶斯"] = make_pipeline(GaussianNB())
    m["逻辑回归"] = make_pipeline(
        LogisticRegression(max_iter=1000, n_jobs=-1, random_state=RNG))
    if not subset:
        m["多层感知机"] = make_pipeline(
            MLPClassifier(hidden_layer_sizes=(128, 64), max_iter=40,
                          early_stopping=True, n_iter_no_change=5,
                          validation_fraction=0.08, random_state=RNG))
    else:
        m["K近邻"] = make_pipeline(
            KNeighborsClassifier(n_neighbors=5, n_jobs=-1))
        m["支持向量机"] = make_pipeline(
            SVC(kernel="rbf", C=1.0, gamma="scale", cache_size=1500, random_state=RNG))
    return m


def run_task(train_df, test_df, task, models, n_train_label):
    y_col = "y_bin" if task == "binary" else "y_multi"
    X_train = train_df[FEATURES]
    y_train = train_df[y_col].values
    X_test = test_df[FEATURES]
    y_test = test_df[y_col].values

    labels = {0: "Normal", 1: "Anomaly"} if task == "binary" else {
        v: k for k, v in CATEGORY_MAP.items()}

    results, preds = [], {}
    for name, pipe in models.items():
        log(f"训练 {name}（{task}，样本 {len(X_train)}）...")
        t = time.time()
        pipe.fit(X_train, y_train)
        fit_s = time.time() - t
        t = time.time()
        y_pred = pipe.predict(X_test)
        pred_s = time.time() - t
        res = evaluate(y_test, y_pred, labels, name, task, len(X_train), fit_s, pred_s)
        results.append(res)
        preds[name] = (y_pred, y_test)
        log(f"  {name}: Acc={res['accuracy']:.4f} F1macro={res['f1_macro']:.4f} "
            f"拟合{fit_s:.1f}s 预测{pred_s:.1f}s")
    return results, preds


def plot_class_distribution(train_df, test_df):
    counts_tr = [int((train_df.y_multi == CATEGORY_MAP[c]).sum()) for c in CLASS_NAMES]
    counts_te = [int((test_df.y_multi == CATEGORY_MAP[c]).sum()) for c in CLASS_NAMES]
    x = np.arange(len(CLASS_NAMES))
    w = 0.38
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    b1 = ax.bar(x - w / 2, counts_tr, w, label="训练集 KDDTrain+", color="#4C72B0")
    b2 = ax.bar(x + w / 2, counts_te, w, label="测试集 KDDTest+", color="#DD8452")
    ax.set_yscale("log")
    ax.set_ylabel("样本数（对数坐标）")
    ax.set_xticks(x)
    ax.set_xticklabels(CLASS_NAMES)
    ax.set_title("NSL-KDD 训练集与测试集类别分布")
    for bars in (b1, b2):
        for r in bars:
            ax.annotate(f"{int(r.get_height())}", (r.get_x() + r.get_width() / 2, r.get_height()),
                        ha="center", va="bottom", fontsize=7)
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig3-1_类别分布.png"))
    plt.close(fig)


def plot_model_comparison(results, task, fname, title):
    names = [r["model"] for r in results]
    acc = [r["accuracy"] for r in results]
    fm = [r["f1_macro"] for r in results]
    x = np.arange(len(names))
    w = 0.38
    fig, ax = plt.subplots(figsize=(8.4, 3.9))
    ax.bar(x - w / 2, acc, w, label="准确率 Accuracy", color="#4C72B0")
    ax.bar(x + w / 2, fm, w, label="宏平均 F1", color="#55A868")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=15)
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


def plot_confusion(y_true, y_pred, labels, fname, title):
    cm = confusion_matrix(y_true, y_pred, labels=list(labels.keys()))
    fig, ax = plt.subplots(figsize=(5.4, 4.6))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))
    ax.set_xticklabels(list(labels.values()), rotation=20)
    ax.set_yticklabels(list(labels.values()))
    ax.set_xlabel("预测类别")
    ax.set_ylabel("真实类别")
    ax.set_title(title)
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center",
                    color="white" if cm[i, j] > cm.max() / 2 else "black", fontsize=9)
    fig.colorbar(im, ax=ax, fraction=0.046)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, fname))
    plt.close(fig)


def aggregate_importance(pipe, top_k=20):
    """把独热编码展开后的重要性聚合回原始 41 维特征。"""
    prep = pipe.named_steps["prep"]
    clf = pipe.named_steps["clf"]
    ohe = prep.named_transformers_["cat"]
    cat_names = list(ohe.get_feature_names_out(CAT_FEATURES))
    names = list(NUM_FEATURES) + cat_names
    imp = clf.feature_importances_
    agg = {f: 0.0 for f in FEATURES}
    for n, v in zip(names, imp):
        base = n
        for c in CAT_FEATURES:
            if n == c or n.startswith(c + "_"):
                base = c
                break
        agg[base] += float(v)
    s = pd.Series(agg).sort_values(ascending=False)
    return s.head(top_k)


def plot_importance(series, fname):
    fig, ax = plt.subplots(figsize=(6.6, 5.2))
    s = series[::-1]
    ax.barh(range(len(s)), s.values, color="#4C72B0")
    ax.set_yticks(range(len(s)))
    ax.set_yticklabels(s.index, fontsize=8)
    ax.set_xlabel("重要性（聚合后）")
    ax.set_title("随机森林特征重要性 Top 20")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, fname))
    plt.close(fig)


def plot_imbalance(df_imb):
    fig, ax = plt.subplots(figsize=(7.6, 3.8))
    x = np.arange(len(df_imb))
    w = 0.26
    ax.bar(x - w, df_imb["宏平均F1"], w, label="宏平均 F1", color="#4C72B0")
    ax.bar(x, df_imb["准确率"], w, label="准确率", color="#8172B3")
    ax.bar(x + w, df_imb["U2R召回"], w, label="U2R 召回率", color="#C44E52")
    ax.set_xticks(x)
    ax.set_xticklabels(df_imb["方案"], rotation=10)
    ax.set_ylim(0, 1.05)
    ax.set_title("不平衡处理方案对比（随机森林，五分类）")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig4-4_不平衡处理对比.png"))
    plt.close(fig)


def main():
    log("加载数据 ...")
    train_df = load("KDDTrain+.txt")
    test_df = load("KDDTest+.txt")
    log(f"训练集 {len(train_df)} 条，测试集 {len(test_df)} 条，特征 {len(FEATURES)} 维")

    plot_class_distribution(train_df, test_df)
    log("已保存 图3-1 类别分布")

    # 计算受限模型用的分层子集（同时保持五分类比例）
    sub_df, _ = train_test_split(
        train_df, train_size=SUBSET_N, random_state=RNG, stratify=train_df["y_multi"])
    log(f"子集样本 {len(sub_df)} 条，五分类分布 "
        f"{sub_df['category'].value_counts().to_dict()}")

    all_results = {"binary": [], "multi": []}
    all_preds = {"binary": {}, "multi": {}}

    def dump_partial(extra=None):
        """分阶段保存，避免后续步骤失败导致前面的结果丢失。"""
        payload = {"binary": all_results["binary"], "multi": all_results["multi"],
                   "imbalance": extra.get("imbalance", []) if extra else [],
                   "meta": {"n_train": len(train_df), "n_test": len(test_df),
                            "subset_n": len(sub_df)}}
        with open(os.path.join(OUT, "results.partial.json"), "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    # ---------- 任务一：二分类 ----------
    log("=" * 60)
    log("任务一：二分类（Normal / Anomaly）")
    res_bin, pred_bin = run_task(train_df, test_df, "binary", build_models(False), "全量")
    res_bin_sub, pred_bin_sub = run_task(sub_df, test_df, "binary", build_models(True), "子集")
    all_results["binary"] = res_bin + res_bin_sub
    all_preds["binary"].update(pred_bin)
    all_preds["binary"].update(pred_bin_sub)
    dump_partial()
    log("二分类结果已暂存 results.partial.json")

    # ---------- 任务二：五分类 ----------
    log("=" * 60)
    log("任务二：五分类（Normal/DoS/Probe/R2L/U2R）")
    res_mul, pred_mul = run_task(train_df, test_df, "multi", build_models(False), "全量")
    res_mul_sub, pred_mul_sub = run_task(sub_df, test_df, "multi", build_models(True), "子集")
    all_results["multi"] = res_mul + res_mul_sub
    all_preds["multi"].update(pred_mul)
    all_preds["multi"].update(pred_mul_sub)
    dump_partial()
    log("五分类结果已暂存 results.partial.json")

    # ---------- 图表 ----------
    plot_model_comparison(all_results["binary"], "binary",
                          "fig4-1_二分类模型对比.png", "二分类：各模型准确率与宏平均 F1")
    plot_model_comparison(all_results["multi"], "multi",
                          "fig4-2_五分类模型对比.png", "五分类：各模型准确率与宏平均 F1")

    multi_labels = {v: k for k, v in CATEGORY_MAP.items()}
    best_multi = max(all_results["multi"], key=lambda r: r["f1_macro"])
    y_pred_best, y_true_best = all_preds["multi"][best_multi["model"]]
    plot_confusion(y_true_best, y_pred_best, multi_labels,
                   "fig4-3_五分类混淆矩阵.png",
                   f"五分类混淆矩阵（{best_multi['model']}）")
    log(f"五分类最佳模型（按宏平均 F1）：{best_multi['model']} "
        f"F1macro={best_multi['f1_macro']:.4f} Acc={best_multi['accuracy']:.4f}")

    # 特征重要性（用全量五分类随机森林）
    log("计算随机森林特征重要性 ...")
    rf_pipe = build_models(False)["随机森林"]
    rf_pipe.fit(train_df[FEATURES], train_df["y_multi"].values)
    imp = aggregate_importance(rf_pipe, 20)
    plot_importance(imp, "fig4-5_特征重要性.png")
    joblib.dump(rf_pipe, os.path.join(OUT, "model_rf_multi.joblib"))
    log("已保存随机森林模型 model_rf_multi.joblib")

    # ---------- 不平衡处理对照（随机森林，五分类） ----------
    log("=" * 60)
    log("不平衡处理对照实验（随机森林，五分类）")
    Xtr = train_df[FEATURES]
    ytr = train_df["y_multi"].values
    Xte = test_df[FEATURES]
    yte = test_df["y_multi"].values
    labels_m = {v: k for k, v in CATEGORY_MAP.items()}

    variants = []

    def eval_variant(name, pipe, X_fit, y_fit):
        t = time.time()
        pipe.fit(X_fit, y_fit)
        fit_s = time.time() - t
        yp = pipe.predict(Xte)
        r = evaluate(yte, yp, labels_m, name, "multi", len(X_fit), fit_s, 0.0)
        r["U2R_recall"] = r["per_class"]["U2R"]["recall"]
        r["R2L_recall"] = r["per_class"]["R2L"]["recall"]
        r["U2R_precision"] = r["per_class"]["U2R"]["precision"]
        r["R2L_precision"] = r["per_class"]["R2L"]["precision"]
        variants.append(r)
        log(f"  {name}: Acc={r['accuracy']:.4f} F1macro={r['f1_macro']:.4f} "
            f"U2R-R={r['U2R_recall']:.4f} R2L-R={r['R2L_recall']:.4f}")

    base_rf = make_pipeline(RandomForestClassifier(
        n_estimators=200, n_jobs=-1, random_state=RNG))
    eval_variant("原始数据", base_rf, Xtr, ytr)

    bal_rf = make_pipeline(RandomForestClassifier(
        n_estimators=200, n_jobs=-1, random_state=RNG, class_weight="balanced"))
    eval_variant("class_weight=balanced", bal_rf, Xtr, ytr)

    # SMOTE：单独作用于训练集（在编码后的数值空间）
    prep = make_preprocessor()
    Xtr_enc = prep.fit_transform(Xtr)
    Xte_enc = prep.transform(Xte)
    smote = SMOTE(random_state=RNG,
                  sampling_strategy={2: 20000, 3: 15000, 4: 8000},
                  k_neighbors=5)
    X_res, y_res = smote.fit_resample(Xtr_enc, ytr)
    log(f"SMOTE 后样本 {len(y_res)}，分布 "
        f"{pd.Series(y_res).value_counts().sort_index().to_dict()}")

    rf_smote = RandomForestClassifier(n_estimators=200, n_jobs=-1, random_state=RNG)
    t = time.time()
    rf_smote.fit(X_res, y_res)
    fit_s = time.time() - t
    yp = rf_smote.predict(Xte_enc)
    r = evaluate(yte, yp, labels_m, "SMOTE", "multi", len(X_res), fit_s, 0.0)
    r["U2R_recall"] = r["per_class"]["U2R"]["recall"]
    r["R2L_recall"] = r["per_class"]["R2L"]["recall"]
    r["U2R_precision"] = r["per_class"]["U2R"]["precision"]
    r["R2L_precision"] = r["per_class"]["R2L"]["precision"]
    variants.append(r)
    log(f"  SMOTE: Acc={r['accuracy']:.4f} F1macro={r['f1_macro']:.4f} "
        f"U2R-R={r['U2R_recall']:.4f} R2L-R={r['R2L_recall']:.4f}")

    rf_smote_bal = RandomForestClassifier(
        n_estimators=200, n_jobs=-1, random_state=RNG, class_weight="balanced")
    t = time.time()
    rf_smote_bal.fit(X_res, y_res)
    fit_s = time.time() - t
    yp = rf_smote_bal.predict(Xte_enc)
    r = evaluate(yte, yp, labels_m, "SMOTE+class_weight", "multi", len(X_res), fit_s, 0.0)
    r["U2R_recall"] = r["per_class"]["U2R"]["recall"]
    r["R2L_recall"] = r["per_class"]["R2L"]["recall"]
    r["U2R_precision"] = r["per_class"]["U2R"]["precision"]
    r["R2L_precision"] = r["per_class"]["R2L"]["precision"]
    variants.append(r)
    log(f"  SMOTE+class_weight: Acc={r['accuracy']:.4f} F1macro={r['f1_macro']:.4f} "
        f"U2R-R={r['U2R_recall']:.4f} R2L-R={r['R2L_recall']:.4f}")

    df_imb = pd.DataFrame([{
        "方案": v["model"], "训练样本": v["n_train"],
        "准确率": round(v["accuracy"], 4),
        "宏平均F1": round(v["f1_macro"], 4),
        "加权F1": round(v["f1_weighted"], 4),
        "R2L召回": round(v["R2L_recall"], 4),
        "R2L精确": round(v["R2L_precision"], 4),
        "U2R召回": round(v["U2R_recall"], 4),
        "U2R精确": round(v["U2R_precision"], 4),
        "拟合秒": round(v["fit_seconds"], 1),
    } for v in variants])
    df_imb.to_csv(os.path.join(OUT, "results_imbalance.csv"), index=False, encoding="utf-8-sig")

    # ---------- 先保存结果，再做图（避免绘图异常导致结果丢失） ----------
    with open(os.path.join(OUT, "results.json"), "w", encoding="utf-8") as f:
        json.dump({"binary": all_results["binary"], "multi": all_results["multi"],
                   "imbalance": variants,
                   "meta": {"n_train": len(train_df), "n_test": len(test_df),
                            "subset_n": len(sub_df)}}, f, ensure_ascii=False, indent=2)
    log("结果已保存 results.json")

    try:
        plot_imbalance(df_imb)
    except Exception as e:
        log(f"不平衡处理对比图绘制失败：{e}")

    for task, res in (("binary", all_results["binary"]), ("multi", all_results["multi"])):
        pd.DataFrame([{
            "模型": r["model"], "训练样本": r["n_train"],
            "准确率": round(r["accuracy"], 4),
            "宏精确率": round(r["precision_macro"], 4),
            "宏召回率": round(r["recall_macro"], 4),
            "宏F1": round(r["f1_macro"], 4),
            "加权F1": round(r["f1_weighted"], 4),
            "拟合秒": round(r["fit_seconds"], 1),
            "单样本延迟ms": round(r["latency_ms_per_sample"], 4),
        } for r in res]).to_csv(os.path.join(OUT, f"results_{task}.csv"),
                                index=False, encoding="utf-8-sig")

    # 逐类指标
    with open(os.path.join(OUT, "per_class_report.txt"), "w", encoding="utf-8") as f:
        for task, res in (("binary", all_results["binary"]), ("multi", all_results["multi"])):
            f.write(f"\n===== {task} =====\n")
            for r in res:
                f.write(f"\n--- {r['model']} (n_train={r['n_train']}) ---\n")
                f.write(f"Acc={r['accuracy']:.4f} F1macro={r['f1_macro']:.4f} "
                        f"F1weighted={r['f1_weighted']:.4f}\n")
                for k, v in r["per_class"].items():
                    f.write(f"  {k:8s} support={v['support']:6d} "
                            f"P={v['precision']:.4f} R={v['recall']:.4f} F1={v['f1']:.4f}\n")

    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8") as f:
        f.write("\n".join(_log))

    log("全部完成。结果已保存到 outputs/experiments/")
    print(df_imb.to_string(index=False))


if __name__ == "__main__":
    main()
