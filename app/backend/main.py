# -*- coding: utf-8 -*-
"""网络异常流量检测系统 —— 后端服务（FastAPI）。

启动：python -m uvicorn app.backend.main:app --host 127.0.0.1 --port 8000
接口：
  GET  /api/meta            模型与特征元信息
  GET  /api/sample          随机取一条测试集样本（用于演示）
  POST /api/detect          单条特征检测
  POST /api/detect/csv      批量 CSV 检测
  GET  /api/records         检测记录
  GET  /api/stats           统计信息（类别分布、时间趋势）
  GET  /                    前端页面
"""
import io
import json
import os
import sqlite3
import sys
from datetime import datetime
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EXP = os.path.join(BASE, "outputs", "experiments")
MODEL_PATH = os.path.join(EXP, "model_final.joblib")
FALLBACK_MODEL = os.path.join(EXP, "model_rf_multi.joblib")
RAW_DIR = os.path.join(BASE, "data", "raw")
DB_PATH = os.path.join(BASE, "outputs", "detections.db")
FRONTEND = os.path.join(BASE, "app", "frontend")

CLASS_NAMES = ["Normal", "DoS", "Probe", "R2L", "U2R"]
CLASS_ZH = {"Normal": "正常流量", "DoS": "拒绝服务攻击",
            "Probe": "探测扫描", "R2L": "远程到本地入侵", "U2R": "本地权限提升"}

# 攻击子类型到五大类的映射（与实验脚本保持一致）
_LABELS_BY_CATEGORY = {
    "dos": {"back", "land", "neptune", "pod", "smurf", "teardrop", "apache2",
            "udpstorm", "processtable", "worm", "mailbomb"},
    "probe": {"satan", "ipsweep", "nmap", "portsweep", "mscan", "saint"},
    "r2l": {"guess_passwd", "ftp_write", "imap", "phf", "multihop", "warezmaster",
            "warezclient", "spy", "xlock", "xsnoop", "snmpguess", "snmpgetattack",
            "httptunnel", "sendmail", "named"},
    "u2r": {"buffer_overflow", "loadmodule", "rootkit", "perl", "sqlattack",
            "xterm", "ps"},
}


_CAT_OF_KEY = {"dos": "DoS", "probe": "Probe", "r2l": "R2L", "u2r": "U2R"}


def _category_of(label: str) -> str:
    lab = str(label).strip().lower()
    if lab == "normal":
        return "Normal"
    for key, labels in _LABELS_BY_CATEGORY.items():
        if lab in labels:
            return _CAT_OF_KEY[key]
    return "Unknown"

FEATURES = [
    "duration", "protocol_type", "service", "flag", "src_bytes", "dst_bytes",
    "land", "wrong_fragment", "urgent", "hot", "num_failed_logins", "logged_in",
    "num_compromised", "root_shell", "su_attempted", "num_root",
    "num_file_creations", "num_shells", "num_access_files",
    "is_host_login", "is_guest_login", "count", "srv_count", "serror_rate",
    "srv_serror_rate", "rerror_rate", "srv_rerror_rate", "same_srv_rate",
    "diff_srv_rate", "srv_diff_host_rate", "dst_host_count",
    "dst_host_srv_count", "dst_host_same_srv_rate", "dst_host_diff_srv_rate",
    "dst_host_same_src_port_rate", "dst_host_srv_diff_host_rate",
    "dst_host_serror_rate", "dst_host_srv_serror_rate", "dst_host_rerror_rate",
    "dst_host_srv_rerror_rate",
]
CAT_FEATURES = ["protocol_type", "service", "flag"]

# 原始数据文件的 41 个特征列（含建模时剔除的常数列 num_outbound_cmds），
# 用于正确读取 KDDTest+.txt（43 列：41 特征 + label + difficulty）。
RAW_FEATURES = FEATURES[:19] + ["num_outbound_cmds"] + FEATURES[19:]
assert len(RAW_FEATURES) == 41, len(RAW_FEATURES)

app = FastAPI(title="网络异常流量检测系统", version="1.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)

_state: Dict[str, Any] = {}


# ---------------- 模型与样本 ----------------
# 可用模型注册表（file 为 outputs/experiments 下的文件名）
MODEL_FILES = {
    "gbdt": {"name": "梯度提升树", "file": "model_final.joblib", "note": "部署模型（五分类）"},
    "rf": {"name": "随机森林", "file": "model_rf_multi.joblib", "note": "对照模型（五分类）"},
}
ACTIVE_PATH = os.path.join(EXP, "active_model.json")


def active_model_id() -> str:
    if "active_id" not in _state:
        aid = "gbdt"
        if os.path.exists(ACTIVE_PATH):
            try:
                with open(ACTIVE_PATH, encoding="utf-8") as f:
                    aid = json.load(f).get("id") or "gbdt"
            except Exception:
                aid = "gbdt"
        if aid not in MODEL_FILES:
            aid = "gbdt"
        _state["active_id"] = aid
    return _state["active_id"]


def get_model():
    aid = active_model_id()
    if _state.get("model_id") != aid:
        path = os.path.join(EXP, MODEL_FILES[aid]["file"])
        if not os.path.exists(path):
            raise HTTPException(503, f"模型文件不存在：{MODEL_FILES[aid]['file']}")
        _state["model"] = joblib.load(path)
        _state["model_id"] = aid
        _state["model_path"] = path
    return _state["model"]


def _model_metrics(aid: str) -> Dict[str, Any]:
    """读取各模型在 KDDTest+ 上的指标（五分类）。"""
    try:
        if aid == "gbdt":
            p = os.path.join(EXP, "model_final_meta.json")
            if os.path.exists(p):
                with open(p, encoding="utf-8") as f:
                    meta = json.load(f)
                return {"accuracy": meta.get("accuracy"), "f1_macro": meta.get("f1_macro")}
        if aid == "rf":
            res = get_metrics()
            rows = [r for r in res.get("multi", [])
                    if r["model"] == "随机森林" and r["n_train"] > 20000]
            if rows:
                return {"accuracy": rows[0]["accuracy"], "f1_macro": rows[0]["f1_macro"]}
    except Exception:
        pass
    return {}


def get_metrics() -> Dict[str, Any]:
    path = os.path.join(EXP, "results.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {}


def get_sample_bank() -> pd.DataFrame:
    if "bank" not in _state:
        path = os.path.join(RAW_DIR, "KDDTest+.txt")
        # 必须给足 43 个列名，否则 pandas 会把首列当作索引，导致所有特征整体错位
        df = pd.read_csv(path, header=None,
                         names=RAW_FEATURES + ["label", "difficulty"])
        if df.shape[1] != 43 or df["protocol_type"].isnull().any():
            raise HTTPException(500, "测试集读取失败：列名与数据列数不匹配")
        _state["bank"] = df
    return _state["bank"]


# ---------------- 数据库 ----------------
def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS detections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                source TEXT,
                category TEXT,
                confidence REAL,
                is_attack INTEGER,
                true_label TEXT,
                model TEXT,
                detail TEXT
            )
        """)
        # 兼容旧库：缺少 model 列时自动补充
        cols = [r[1] for r in con.execute("PRAGMA table_info(detections)").fetchall()]
        if "model" not in cols:
            con.execute("ALTER TABLE detections ADD COLUMN model TEXT")
        con.commit()


def save_record(source: str, category: str, confidence: float,
                true_label: Optional[str] = None, detail: Optional[dict] = None,
                model: Optional[str] = None):
    with sqlite3.connect(DB_PATH) as con:
        con.execute(
            "INSERT INTO detections (created_at, source, category, confidence,"
            " is_attack, true_label, model, detail) VALUES (?,?,?,?,?,?,?,?)",
            (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), source, category,
             confidence, 0 if category == "Normal" else 1, true_label, model,
             json.dumps(detail or {}, ensure_ascii=False)),
        )
        con.commit()


# ---------------- 预测 ----------------
def predict_rows(rows: List[Dict[str, Any]], source: str,
                 true_labels: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    model = get_model()
    df = pd.DataFrame(rows)
    missing = [c for c in FEATURES if c not in df.columns]
    if missing:
        raise HTTPException(400, f"缺少特征列：{missing[:5]}...共 {len(missing)} 个")
    X = df[FEATURES]
    proba = model.predict_proba(X)
    classes = list(model.named_steps["clf"].classes_)
    out = []
    for i, row in enumerate(df.itertuples(index=False)):
        idx = int(np.argmax(proba[i]))
        cat = CLASS_NAMES[int(classes[idx])]
        conf = float(proba[i][idx])
        dist = {CLASS_NAMES[int(c)]: float(p) for c, p in zip(classes, proba[i])}
        rec = {
            "category": cat,
            "category_zh": CLASS_ZH[cat],
            "confidence": round(conf, 4),
            "distribution": {k: round(v, 4) for k, v in dist.items()},
            "is_attack": cat != "Normal",
        }
        if true_labels is not None and i < len(true_labels):
            rec["true_label"] = true_labels[i]
        out.append(rec)
        mid = active_model_id()
        save_record(source, cat, conf,
                    true_labels[i] if true_labels and i < len(true_labels) else None,
                    model=MODEL_FILES[mid]["name"])
    return out


class DetectRequest(BaseModel):
    features: Dict[str, Any] = Field(..., description="41 维特征键值对")
    true_label: Optional[str] = None


@app.on_event("startup")
def _startup():
    init_db()


@app.get("/api/models")
def api_models():
    active = active_model_id()
    out = []
    for mid, info in MODEL_FILES.items():
        path = os.path.join(EXP, info["file"])
        out.append({
            "id": mid,
            "name": info["name"],
            "file": info["file"],
            "note": info["note"],
            "available": os.path.exists(path),
            "active": mid == active,
            "metrics": _model_metrics(mid),
        })
    return {"active": active, "models": out}


class ModelSelect(BaseModel):
    id: str


@app.post("/api/models/active")
def api_select_model(req: ModelSelect):
    mid = (req.id or "").strip()
    if mid not in MODEL_FILES:
        raise HTTPException(404, f"未知模型：{mid}")
    path = os.path.join(EXP, MODEL_FILES[mid]["file"])
    if not os.path.exists(path):
        raise HTTPException(400, f"模型文件不存在：{MODEL_FILES[mid]['file']}")
    try:
        new_model = joblib.load(path)
    except Exception as e:
        raise HTTPException(500, f"模型加载失败：{e}")
    with open(ACTIVE_PATH, "w", encoding="utf-8") as f:
        json.dump({"id": mid}, f, ensure_ascii=False)
    _state["active_id"] = mid
    _state["model"] = new_model
    _state["model_id"] = mid
    return {"active": mid, "name": MODEL_FILES[mid]["name"]}


@app.post("/api/csv/preview")
async def api_csv_preview(file: UploadFile = File(...)):
    raw = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(raw))
    except Exception as e:
        raise HTTPException(400, f"CSV 解析失败：{e}")
    cols = [str(c) for c in df.columns]
    missing = [c for c in FEATURES if c not in cols]
    head = df.head(5).copy()
    preview = head.astype(str).replace({"nan": "", "None": ""}).to_dict(orient="records")
    return {
        "n_rows": int(len(df)),
        "n_cols": int(len(cols)),
        "columns": cols,
        "missing": missing,
        "has_label": "label" in cols,
        "preview": preview,
    }


@app.get("/api/meta")
def api_meta():
    aid = active_model_id()
    info = MODEL_FILES.get(aid, {})
    return {
        "model": info.get("name", aid),
        "model_id": aid,
        "model_note": info.get("note", ""),
        "classes": [{"name": c, "zh": CLASS_ZH[c]} for c in CLASS_NAMES],
        "features": FEATURES,
        "cat_features": CAT_FEATURES,
        "metrics": _model_metrics(aid),
        "dataset": {"train": 125973, "test": 22544},
    }


def _to_py(v):
    """把 numpy/pandas 标量转换为原生 Python 类型，避免 JSON 序列化失败。"""
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return float(v)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    return v


@app.get("/api/sample")
def api_sample(category: Optional[str] = Query(None, description="Normal/DoS/Probe/R2L/U2R/anomaly")):
    """从官方测试集中随机取一条记录，用于演示与核对。

    category 取 any/normal/anomaly，或 DoS、Probe、R2L、U2R 之一。
    """
    bank = get_sample_bank()
    df = bank
    cat = (category or "any").strip().lower()
    if cat not in {"", "any"}:
        if cat == "normal":
            df = bank[bank["label"].str.lower() == "normal"]
        elif cat == "anomaly":
            df = bank[bank["label"].str.lower() != "normal"]
        else:
            # 按五大类筛选：借助实验脚本的映射规则
            df = bank[bank["label"].str.lower().isin(_LABELS_BY_CATEGORY.get(cat, set()))]
        if df.empty:
            raise HTTPException(404, f"测试集中没有类别为 {category} 的样本")

    row = df.sample(1, random_state=None).iloc[0]
    true_label = str(row["label"])
    features = {f: _to_py(row[f]) for f in FEATURES}
    return {"features": features, "true_label": true_label,
            "true_category": _category_of(true_label)}


@app.post("/api/detect")
def api_detect(req: DetectRequest):
    result = predict_rows([req.features], "manual", [req.true_label] if req.true_label else None)
    return result[0]


@app.post("/api/detect/csv")
async def api_detect_csv(file: UploadFile = File(...)):
    raw = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(raw))
    except Exception as e:
        raise HTTPException(400, f"CSV 解析失败：{e}")
    if "label" in df.columns:
        truth = df["label"].astype(str).tolist()
    else:
        truth = None
    rows = df.to_dict(orient="records")
    preds = predict_rows(rows, "batch", truth)
    summary = {c: sum(1 for p in preds if p["category"] == c) for c in CLASS_NAMES}
    return {"total": len(preds), "summary": summary, "results": preds}


@app.get("/api/records")
def api_records(limit: int = 50):
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        rows = con.execute(
            "SELECT id, created_at, source, category, confidence, true_label, model"
            " FROM detections ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


@app.get("/api/stats")
def api_stats():
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        total = con.execute("SELECT COUNT(*) c FROM detections").fetchone()["c"]
        dist = {r["category"]: r["c"] for r in con.execute(
            "SELECT category, COUNT(*) c FROM detections GROUP BY category")}
        trend = [dict(r) for r in con.execute(
            "SELECT substr(created_at, 1, 13) hour, COUNT(*) c,"
            " SUM(CASE WHEN is_attack=1 THEN 1 ELSE 0 END) attack"
            " FROM detections GROUP BY hour ORDER BY hour DESC LIMIT 24")]
    return {"total": total, "distribution": dist,
            "attacks": sum(v for k, v in dist.items() if k != "Normal"),
            "trend": list(reversed(trend))}


if os.path.isdir(FRONTEND):
    app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
