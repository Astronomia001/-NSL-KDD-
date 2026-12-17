# -*- coding: utf-8 -*-
"""NSL-KDD 数据集基础统计：用于毕设论文第 3 章数据描述部分。"""
import io
import os
import sys
import json
from collections import Counter

import numpy as np
import pandas as pd

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "data", "raw")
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

DOS = {"back", "land", "neptune", "pod", "smurf", "teardrop", "apache2",
       "udpstorm", "processtable", "worm", "mailbomb"}
PROBE = {"satan", "ipsweep", "nmap", "portsweep", "mscan", "saint"}
R2L = {"guess_passwd", "ftp_write", "imap", "phf", "multihop", "warezmaster",
       "warezclient", "spy", "xlock", "xsnoop", "snmpguess", "snmpgetattack",
       "httptunnel", "sendmail", "named"}
U2R = {"buffer_overflow", "loadmodule", "rootkit", "perl", "sqlattack",
       "xterm", "ps"}


def cat(attack):
    a = attack.lower()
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
    return "Unknown"


def load(name):
    df = pd.read_csv(os.path.join(BASE, name), header=None, names=COLS)
    df["category"] = df["label"].map(cat)
    df["binary"] = np.where(df["category"] == "Normal", "Normal", "Anomaly")
    return df


def main():
    out = {}
    for name in ["KDDTrain+.txt", "KDDTrain+_20Percent.txt", "KDDTest+.txt", "KDDTest-21.txt"]:
        df = load(name)
        out[name] = {
            "rows": int(len(df)),
            "binary": {k: int(v) for k, v in df["binary"].value_counts().items()},
            "category": {k: int(v) for k, v in df["category"].value_counts().items()},
            "attack_subtypes": {k: int(v) for k, v in df["label"].value_counts().items()},
            "difficulty_min_max": [int(df["difficulty"].min()), int(df["difficulty"].max())],
            "duplicates": int(df.duplicated().sum()),
        }

    df = load("KDDTrain+.txt")
    print("== 训练集 前 5 行 ==")
    print(df.head().to_string())
    print()
    print("== 列类型（object 即类别型特征） ==")
    print(df.dtypes[df.dtypes == object])
    print()
    for name, info in out.items():
        print(f"== {name} ==")
        print("行数:", info["rows"])
        print("二分类分布:", info["binary"])
        print("五分类分布:", info["category"])
        print("难度范围:", info["difficulty_min_max"])
        print("整行重复数:", info["duplicates"])
        print()
    print("== 训练集攻击子类型计数 ==")
    print(json.dumps(out["KDDTrain+.txt"]["attack_subtypes"], ensure_ascii=False, indent=1))
    print()
    print("== 训练集中出现、测试集中未出现的攻击子类型（新攻击） ==")
    tr = set(out["KDDTrain+.txt"]["attack_subtypes"])
    te = set(out["KDDTest+.txt"]["attack_subtypes"])
    print(sorted(te - tr))
    print()
    print("== 类别型特征取值个数 ==")
    for c in ["protocol_type", "service", "flag"]:
        print(c, df[c].nunique(), sorted(df[c].unique())[:15])
    print()
    num = df.select_dtypes(include=[np.number]).drop(columns=["difficulty"])
    print("== 数值特征：取值范围与唯一值极少的列 ==")
    low = [(c, int(num[c].nunique())) for c in num.columns if num[c].nunique() <= 3]
    print("唯一值<=3 的列:", low)
    print("全零列:", [c for c in num.columns if num[c].abs().sum() == 0])
    with open(os.path.join(ROOT, "scripts", "nslkdd_stats.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("\n已保存 nslkdd_stats.json")


if __name__ == "__main__":
    main()
