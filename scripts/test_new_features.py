# -*- coding: utf-8 -*-
"""验证新增接口：模型列表、模型切换、CSV 预览。"""
import json
import os
import sys
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = os.environ.get("DSH_TEST_BASE", "http://127.0.0.1:8012")
CSV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "outputs", "batch_demo.csv")


def call(path, method="GET", payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:200]


ok = True
print("--- GET /api/models")
st, body = call("/api/models")
print("   ", st, json.dumps(body, ensure_ascii=False)[:260])
ok &= st == 200 and len(body["models"]) >= 2

print("--- 切换到随机森林")
st, body = call("/api/models/active", "POST", {"id": "rf"})
print("   ", st, body)
ok &= st == 200
st, meta = call("/api/meta")
print("     meta.model =", meta.get("model"), " acc =", meta.get("metrics", {}).get("accuracy"))
ok &= meta.get("model") == "随机森林"

print("--- 用随机森林做一次检测")
st, s = call("/api/sample?category=DoS")
st, d = call("/api/detect", "POST", {"features": s["features"]})
print("   ", st, d.get("category"), round(d.get("confidence", 0), 3) if isinstance(d, dict) else d)
ok &= st == 200

print("--- 切回梯度提升树")
st, body = call("/api/models/active", "POST", {"id": "gbdt"})
print("   ", st, body)
ok &= st == 200
st, meta = call("/api/meta")
ok &= meta.get("model") == "梯度提升树"

print("--- 非法模型 id")
st, body = call("/api/models/active", "POST", {"id": "xxx"})
print("   ", st, body)
ok &= st == 404

print("--- CSV 预览（multipart）")


def upload(path, filepath):
    import mimetypes
    boundary = "----testboundary1234"
    with open(filepath, "rb") as f:
        content = f.read()
    body = (f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="demo.csv"\r\n'
            f"Content-Type: text/csv\r\n\r\n").encode() + content + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(BASE + path, data=body, method="POST",
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:200]


st, body = upload("/api/csv/preview", CSV)
print("   ", st, {k: body[k] for k in ("n_rows", "n_cols", "missing", "has_label")} if isinstance(body, dict) else body)
ok &= st == 200 and isinstance(body, dict) and body["missing"] == [] and body["n_rows"] == 200

st, body = upload("/api/detect/csv", CSV)
print("    批量:", st, body.get("total") if isinstance(body, dict) else body)
ok &= st == 200

print("\n结果：", "全部通过" if ok else "存在失败项")
sys.exit(0 if ok else 1)
