# -*- coding: utf-8 -*-
"""通过真实 HTTP 请求验证后端接口（需先启动 uvicorn）。"""
import json
import os
import sys
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = os.environ.get("DSH_TEST_BASE", "http://127.0.0.1:8011")


def call(path, method="GET", payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:300]


ok = True

print("--- GET /api/meta")
st, body = call("/api/meta")
print("   ", st, body.get("model") if isinstance(body, dict) else body)
ok &= st == 200

print("--- GET /api/sample")
st, sample = call("/api/sample")
print("   ", st, sample.get("true_label") if isinstance(sample, dict) else sample)
ok &= st == 200
if not isinstance(sample, dict):
    print("\n/api/sample 不可用，后续接口测试跳过")
    sys.exit(1)

print("--- POST /api/detect")
st, res = call("/api/detect", "POST", {"features": sample["features"]})
print("   ", st, res if st != 200 else
      f"{res['category']} conf={res['confidence']:.3f}")
ok &= st == 200

print("--- POST /api/detect（构造缺列，应返回 400 而不是 500）")
bad = {k: v for i, (k, v) in enumerate(sample["features"].items()) if i > 0}
st, res = call("/api/detect", "POST", {"features": bad})
print("   ", st, str(res)[:120])
ok &= st == 400

print("--- GET /api/stats")
st, stats = call("/api/stats")
print("   ", st, str(stats)[:100])
ok &= st == 200

print("--- GET /api/records")
st, recs = call("/api/records?limit=3")
print("   ", st, f"{len(recs)} 条")
ok &= st == 200

print("--- GET /（前端页面）")
try:
    with urllib.request.urlopen(BASE + "/", timeout=20) as r:
        html = r.read().decode("utf-8", "replace")
    print("   ", r.status, f"{len(html)} 字节，含标题：{'网络异常流量检测系统' in html}")
    ok &= r.status == 200 and "网络异常流量检测系统" in html
except Exception as e:
    print("    失败", e)
    ok = False

print("\n结果：", "全部通过" if ok else "存在失败项")
sys.exit(0 if ok else 1)
