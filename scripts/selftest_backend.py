# -*- coding: utf-8 -*-
"""后端自检：逐项验证样本读取、单条检测、批量检测、统计接口。"""
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import warnings

warnings.filterwarnings("ignore")

from app.backend import main as B

failures = []


def check(name, cond, detail=""):
    print(("  [OK]   " if cond else "  [FAIL] ") + name + (f"  {detail}" if detail else ""))
    if not cond:
        failures.append(name)


print("=== 1. 样本库读取 ===")
bank = B.get_sample_bank()
check("列数为 43", bank.shape[1] == 43, f"实际 {bank.shape[1]}")
check("行数为 22544", len(bank) == 22544, f"实际 {len(bank)}")
check("protocol_type 取值合法",
      set(bank["protocol_type"].unique()) <= {"tcp", "udp", "icmp"},
      str(sorted(set(bank["protocol_type"].unique()))[:5]))
check("service 为字符串值", isinstance(bank["service"].iloc[0], str),
      repr(bank["service"].iloc[0]))
check("flag 取值合法", set(bank["flag"].unique()) <=
      {"SF", "S0", "REJ", "RSTO", "RSTR", "SH", "S1", "S2", "S3", "RSTOS0", "OTH"},
      str(sorted(set(bank["flag"].unique())))[:60])
check("duration 为数值", str(bank["duration"].dtype).startswith(("int", "float")))
check("label 均为攻击名或 normal",
      bank["label"].str.lower().eq("normal").sum() == 9711,
      f"normal 数 {bank['label'].str.lower().eq('normal').sum()}")

print("\n=== 2. 各类别采样 ===")
for cat in ["normal", "anomaly", "DoS", "Probe", "R2L", "U2R"]:
    try:
        s = B.api_sample(cat)
        feats = s["features"]
        ok = (len(feats) == 40
              and feats["protocol_type"] in {"tcp", "udp", "icmp"}
              and (s["true_category"] != "Normal" if cat == "anomaly"
                   else s["true_category"] == ("Normal" if cat == "normal" else
                                               {"dos": "DoS", "probe": "Probe",
                                                "r2l": "R2L", "u2r": "U2R"}[cat.lower()])))
        print(f"  [{ 'OK' if ok else 'FAIL'} ] category={cat:8s} 真实标签={s['true_label']:12s} "
              f"类别={s['true_category']:6s} proto={feats['protocol_type']}")
        if not ok:
            failures.append(f"sample-{cat}")
    except Exception as e:
        print(f"  [FAIL] category={cat}: {e}")
        failures.append(f"sample-{cat}")

print("\n=== 3. 单条检测 ===")
correct = 0
total = 0
for cat in ["normal", "DoS", "Probe", "R2L", "U2R"]:
    for _ in range(3):
        s = B.api_sample(cat)
        try:
            r = B.api_detect(B.DetectRequest(features=s["features"]))
            total += 1
            hit = (r["category"] == s["true_category"])
            correct += int(hit)
            print(f"  真实={s['true_category']:6s} 预测={r['category']:6s} "
                  f"置信={r['confidence']:.3f} {'✓' if hit else '✗'}")
        except Exception as e:
            print(f"  [FAIL] 检测异常（真实 {cat}）: {type(e).__name__}: {e}")
            failures.append("detect")

print(f"\n  单条检测样本一致率：{correct}/{total}")
check("单条检测无异常", total == 15 and len([f for f in failures if f == 'detect']) == 0)

print("\n=== 4. 统计接口 ===")
try:
    st = B.api_stats()
    check("stats 返回正常", isinstance(st, dict) and "total" in st, str(st)[:80])
except Exception as e:
    check("stats 返回正常", False, str(e))

print("\n=== 5. 模型信息 ===")
try:
    meta = B.api_meta()
    check("meta 含模型名与指标", bool(meta.get("model")) and bool(meta.get("metrics")),
          f"{meta.get('model')} acc={meta.get('metrics', {}).get('accuracy')}")
except Exception as e:
    check("meta 返回正常", False, str(e))

print("\n===== 结果 =====")
if failures:
    print("失败项：", failures)
    sys.exit(1)
print("全部通过")
