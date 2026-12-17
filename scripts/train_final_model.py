# -*- coding: utf-8 -*-
"""训练并保存系统上线用的最终模型（梯度提升树，五分类）。

选择依据（见实验结果）：
- 准确率 0.7824，为全部模型最高；
- 宏平均 F1 0.5680，与最优的多层感知机（0.5766）接近；
- U2R 召回率 0.3134，为全部模型最高，稀有攻击检出能力最好；
- 拟合仅约 1.5 s，单样本推理延迟约 0.003 ms，满足在线检测需求。
"""
import io
import json
import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "8")

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score, f1_score

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from experiment_nslkdd import (CATEGORY_MAP, FEATURES, make_pipeline, load)

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, "outputs", "experiments")

train = load("KDDTrain+.txt")
test = load("KDDTest+.txt")

clf = HistGradientBoostingClassifier(random_state=42, early_stopping=True,
                                     validation_fraction=0.1)
pipe = make_pipeline(clf)
pipe.fit(train[FEATURES], train["y_multi"].values)

pred = pipe.predict(test[FEATURES])
acc = accuracy_score(test["y_multi"].values, pred)
f1m = f1_score(test["y_multi"].values, pred, average="macro")

path = os.path.join(OUT, "model_final.joblib")
joblib.dump(pipe, path)
print(f"saved {path}")
print(f"accuracy={acc:.4f} f1_macro={f1m:.4f}")

meta = {
    "model": "HistGradientBoostingClassifier",
    "task": "5-class",
    "accuracy": float(acc),
    "f1_macro": float(f1m),
    "classes": [k for k, _ in sorted(CATEGORY_MAP.items(), key=lambda x: x[1])],
    "n_features": len(FEATURES),
}
with open(os.path.join(OUT, "model_final_meta.json"), "w", encoding="utf-8") as f:
    json.dump(meta, f, ensure_ascii=False, indent=2)
print("meta saved")
