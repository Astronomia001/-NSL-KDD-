# -*- coding: utf-8 -*-
"""特征数量对检测性能的影响实验。

以随机森林在训练集上给出的特征重要性排序为依据，依次取前 k 个原始特征，
使用梯度提升树（部署模型）做五分类，观察准确率、宏平均 F1 与稀有类召回的变化。
"""
import io
import json
import os
import sys
import time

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
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from experiment_nslkdd import (CAT_FEATURES, CATEGORY_MAP, FEATURES, NUM_FEATURES,
                               aggregate_importance, load)

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "outputs", "experiments")
FIG = os.path.join(OUT, "figures")

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "PingFang SC", "Heiti SC", "Songti SC",
                                        "Arial Unicode MS", "DengXian"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 150


def build_pipeline(features, clf):
    # 子集特征仍按原始顺序排列，保证与主实验（k=40）完全一致
    chosen = set(features)
    num = [f for f in NUM_FEATURES if f in chosen]
    cat = [f for f in CAT_FEATURES if f in chosen]
    ct = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), num),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat),
        ],
        remainder="drop", verbose_feature_names_out=False,
    )
    return Pipeline([("prep", ct), ("clf", clf)])


def main():
    train = load("KDDTrain+.txt")
    test = load("KDDTest+.txt")
    y_train = train["y_multi"].values
    y_test = test["y_multi"].values

    # 随机森林的特征重要性作为排序依据（重新训练，避免旧版 sklearn 的 pickle 不兼容）
    from sklearn.ensemble import RandomForestClassifier
    rf = Pipeline([
        ("prep", ColumnTransformer(
            transformers=[
                ("num", StandardScaler(), [f for f in FEATURES if f not in CAT_FEATURES]),
                ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT_FEATURES),
            ],
            remainder="drop", verbose_feature_names_out=False)),
        ("clf", RandomForestClassifier(n_estimators=200, n_jobs=-1, random_state=42)),
    ])
    t = time.time()
    rf.fit(train[FEATURES], y_train)
    print(f"随机森林重训完成（{time.time() - t:.1f}s）")
    joblib.dump(rf, os.path.join(OUT, "model_rf_multi.joblib"))
    imp = aggregate_importance(rf, top_k=len(FEATURES))
    ranking = list(imp.index)
    print("特征重要性排序前 15：")
    print(", ".join(ranking[:15]))

    ks = [5, 10, 15, 20, 25, 30, 35, 40]
    seeds = [42, 43, 44]
    rows = []
    for k in ks:
        feats = ranking[:k]
        seed_metrics = []
        for sd in seeds:
            clf = HistGradientBoostingClassifier(random_state=sd, early_stopping=True,
                                                 validation_fraction=0.1)
            pipe = build_pipeline(feats, clf)
            t = time.time()
            pipe.fit(train[feats], y_train)
            fit_s = time.time() - t
            pred = pipe.predict(test[feats])
            acc = accuracy_score(y_test, pred)
            f1m = f1_score(y_test, pred, average="macro")
            u2r_rec = float((pred[y_test == 4] == 4).mean())
            r2l_rec = float((pred[y_test == 3] == 3).mean())
            n_enc = len(pipe.named_steps["prep"].transform(test[feats].iloc[:1]).tolist()[0])
            seed_metrics.append({"seed": sd, "accuracy": acc, "f1_macro": f1m,
                                 "u2r_recall": u2r_rec, "r2l_recall": r2l_rec,
                                 "fit_seconds": fit_s})
        arr = {m: np.array([x[m] for x in seed_metrics])
               for m in ("accuracy", "f1_macro", "u2r_recall", "r2l_recall", "fit_seconds")}
        rows.append({
            "k": k, "encoded_dim": n_enc,
            "accuracy": float(arr["accuracy"].mean()),
            "f1_macro": float(arr["f1_macro"].mean()),
            "u2r_recall": float(arr["u2r_recall"].mean()),
            "r2l_recall": float(arr["r2l_recall"].mean()),
            "fit_seconds": float(arr["fit_seconds"].mean()),
            "accuracy_std": float(arr["accuracy"].std()),
            "f1_macro_std": float(arr["f1_macro"].std()),
            "u2r_recall_std": float(arr["u2r_recall"].std()),
            "r2l_recall_std": float(arr["r2l_recall"].std()),
            "seeds": seed_metrics,
            "features": feats,
        })
        print(f"k={k:2d}  编码维度={n_enc:3d}  "
              f"Acc={arr['accuracy'].mean():.4f}±{arr['accuracy'].std():.4f}  "
              f"宏F1={arr['f1_macro'].mean():.4f}±{arr['f1_macro'].std():.4f}  "
              f"U2R召回={arr['u2r_recall'].mean():.4f}±{arr['u2r_recall'].std():.4f}  "
              f"R2L召回={arr['r2l_recall'].mean():.4f}±{arr['r2l_recall'].std():.4f}")

    with open(os.path.join(OUT, "feature_count.json"), "w", encoding="utf-8") as f:
        json.dump({"ranking": ranking, "seeds": seeds, "results": rows},
                  f, ensure_ascii=False, indent=2)

    df = pd.DataFrame(rows)
    df.drop(columns=["features", "seeds"]).to_csv(
        os.path.join(OUT, "feature_count.csv"), index=False, encoding="utf-8-sig")

    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    ax.errorbar(df["k"], df["accuracy"], yerr=df["accuracy_std"], marker="o",
                capsize=3, label="准确率")
    ax.errorbar(df["k"], df["f1_macro"], yerr=df["f1_macro_std"], marker="s",
                capsize=3, label="宏平均 F1")
    ax.errorbar(df["k"], df["u2r_recall"], yerr=df["u2r_recall_std"], marker="^",
                capsize=3, label="U2R 召回率")
    ax.errorbar(df["k"], df["r2l_recall"], yerr=df["r2l_recall_std"], marker="v",
                capsize=3, label="R2L 召回率")
    ax.set_xlabel("保留特征数 k")
    ax.set_ylabel("指标值（3 次随机种子均值 ± 标准差）")
    ax.set_xticks(df["k"])
    ax.set_ylim(0, 1.0)
    ax.set_title("特征数量对五分类检测性能的影响（梯度提升树）")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8.5, ncol=2)
    for x, y in zip(df["k"], df["f1_macro"]):
        ax.annotate(f"{y:.3f}", (x, y), textcoords="offset points", xytext=(0, -14),
                    ha="center", fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig4-6_特征数-性能.png"))
    plt.close(fig)
    print("saved:", os.path.join(FIG, "fig4-6_特征数-性能.png"))


if __name__ == "__main__":
    main()
