# -*- coding: utf-8 -*-
"""重新生成批量检测演示 CSV（40 维特征 + label），供接口测试使用。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from experiment_nslkdd import FEATURES, load

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

df = load("KDDTest+.txt")
sub = df.sample(200, random_state=7)[FEATURES + ["label"]]
out = os.path.join(BASE, "outputs", "batch_demo.csv")
sub.to_csv(out, index=False, encoding="utf-8-sig")
print("saved", out, sub.shape)
