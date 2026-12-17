# -*- coding: utf-8 -*-
"""下载 NSL-KDD 数据集并解压到 data/raw/。

用法：
    python scripts/download_nslkdd.py

默认依次尝试 Hugging Face 镜像与官方站点；也可通过环境变量 NSLKDD_URL 指定直链。
若 data/raw 中已存在 KDDTrain+.txt 与 KDDTest+.txt 则直接跳过。
"""
import os
import shutil
import sys
import tempfile
import urllib.request
import zipfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
ZIP_PATH = os.path.join(ROOT, "data", "NSL-KDD.zip")
NEED = ["KDDTrain+.txt", "KDDTest+.txt"]
URLS = [
    "https://hf-mirror.com/datasets/hugobecerra/DATASET_NSLKDD/resolve/main/NSL-KDD.zip",
    "https://huggingface.co/datasets/hugobecerra/DATASET_NSLKDD/resolve/main/NSL-KDD.zip",
]


def download(url, dest):
    print("下载:", url)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=180) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f)


def main():
    os.makedirs(RAW, exist_ok=True)
    if all(os.path.exists(os.path.join(RAW, n)) for n in NEED):
        print("data/raw 中已存在所需文件，跳过下载。")
        return

    urls = ([os.environ["NSLKDD_URL"]] if os.environ.get("NSLKDD_URL") else []) + URLS
    if not os.path.exists(ZIP_PATH) or os.path.getsize(ZIP_PATH) < 1_000_000:
        ok = False
        for url in urls:
            try:
                download(url, ZIP_PATH)
                ok = True
                break
            except Exception as e:
                print("  下载失败:", e)
        if not ok:
            print("所有下载源均不可用，请手动下载 NSL-KDD.zip 并放到 data/ 目录后重试。")
            sys.exit(1)

    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(ZIP_PATH) as z:
            z.extractall(tmp)
        copied = {}
        for dirpath, _, files in os.walk(tmp):
            for name in files:
                if name in NEED or name.endswith((".txt", ".arff")) and name.startswith("KDD"):
                    target = os.path.join(RAW, name)
                    if name not in copied:
                        shutil.copy2(os.path.join(dirpath, name), target)
                        copied[name] = True
    missing = [n for n in NEED if not os.path.exists(os.path.join(RAW, n))]
    if missing:
        print("解压后缺少文件:", missing)
        sys.exit(1)
    for n in NEED:
        with open(os.path.join(RAW, n), encoding="utf-8", errors="replace") as f:
            lines = sum(1 for _ in f)
        print(f"  {n}: {lines} 行")
    print("已就绪：data/raw/ 下的 NSL-KDD 文件。")


if __name__ == "__main__":
    main()
