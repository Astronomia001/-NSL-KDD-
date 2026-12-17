# 基于 NSL-KDD 与机器学习的网络异常流量检测系统

## 项目简介

本项目以 NSL-KDD 数据集为基础，完成从数据预处理、多模型对比实验、类别不平衡处理、
特征重要性分析到 Web 检测系统实现的完整链路。系统采用前后端分离架构，支持**单条流量检测、
批量 CSV 检测、检测记录查询、统计看板、模型查看与切换**。

## 主要结果（官方划分 KDDTrain+ / KDDTest+）

| 任务 | 模型 | 准确率 | 宏平均 F1 | 说明 |
|---|---|---|---|---|
| 二分类 | 梯度提升树 | 0.8092 | 0.8091 | 全部模型中最优 |
| 五分类 | 梯度提升树（部署模型） | 0.7824 | 0.5680 | U2R 召回 0.3134 |
| 五分类 | 多层感知机 | 0.7578 | 0.5766 | 宏 F1 最优 |
| 五分类（不平衡对照） | 随机森林 + SMOTE + class_weight | 0.7438 | 0.5410 | 稀有类召回提升有限 |

> 说明：在严格保持官方训练/测试划分、预处理仅用训练集拟合的评测协议下，指标处于 0.75～0.81，
> 不存在随机重划分情形下虚高的 99%。实验详见 `docs/实验结果与分析.md` 与 `outputs/experiments/`。

## 目录结构

```
app/
  backend/main.py      FastAPI 后端（模型服务、记录、统计）
  frontend/index.html  单页前端（检测 / 数据导入 / 模型管理）
scripts/
  experiment_nslkdd.py       基线对比实验（二分类 + 五分类 + 不平衡对照）
  train_final_model.py       训练并保存部署模型
  feature_count_experiment.py 特征数量—性能实验
  summarize_results.py       生成实验结果与分析
  build_thesis.py            生成毕业设计说明书
  run_all.py                 端到端一键重跑
  ...                        其他辅助脚本
docs/
  毕业设计说明书_第1-5章_初稿.docx
  实验结果与分析.docx / .md
  资料汇编_NSL-KDD与机器学习异常流量检测.docx
outputs/
  experiments/  实验结果、图表（figures/）与模型文件（model_final.joblib）
  figures/      说明书设计图与界面截图
  batch_demo.csv 批量检测演示数据（200 条）
```

## 快速开始

### 1. 准备数据

由于数据集体积较大（约 147 MB），未随仓库分发。可以自动下载：

```bash
python scripts/download_nslkdd.py
```

或手动下载 NSL-KDD 官方文件并放置到 `data/raw/`（至少需要 `KDDTrain+.txt` 与 `KDDTest+.txt`）：

- https://www.unb.ca/cic/datasets/nsl.html （官方说明，文件已下架）
- 镜像：Hugging Face `hugobecerra/DATASET_NSLKDD`、`Mireu-Lab/NSL-KDD`；GitHub `kuharan/NSL-KDD-Dataset`、`jayfeng7/NSL_KDD`

### 2. 安装依赖

建议使用 Python 3.12（与实验环境一致）：

```bash
python3.12 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
```

> 注：`requirements.txt` 中固定 `scikit-learn==1.9.1`，与仓库内已保存的模型文件
> `outputs/experiments/model_final.joblib` 一致；若你的平台没有该版本的 wheel，
> 可以放宽版本后重新运行 `python scripts/train_final_model.py` 生成模型。

### 3. 启动系统

```bash
python -m uvicorn app.backend.main:app --host 127.0.0.1 --port 8010
```

浏览器打开 <http://127.0.0.1:8010>。

### 4. 可选：重新运行实验

```bash
python scripts/run_all.py
```

`run_all.py` 依次执行：数据统计、基线实验、训练部署模型、重绘图表、特征数量实验、
生成实验文档与说明书、一致性自检、启动服务并做接口测试。若模型文件缺失，可先运行前两步生成；
其余步骤仅用于复现文档。

## 在 macOS（或 Linux）上继续工作

可以先在 Mac 上克隆仓库继续；脚本均已改为相对仓库根目录定位文件，不再写死 Windows 路径。

```bash
git clone https://github.com/Astronomia001/-NSL-KDD-.git
cd -- -NSL-KDD-            # 仓库名以连字符开头，需加 --
# 或： git clone ... nsl-kdd && cd nsl-kdd

# 建议 Python 3.12
python3.12 -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/download_nslkdd.py      # 下载数据集到 data/raw/（或手动放置）
python -m uvicorn app.backend.main:app --host 127.0.0.1 --port 8010
```

说明：

- **不在仓库里的内容**（需自行准备或在 Mac 上重新生成）：`data/raw/` 原始数据集、
  `outputs/experiments/model_rf_multi.joblib`（约 25 MB，可用 `run_all.py` 重新生成）、
  `outputs/detections.db`（运行产物）、以及含个人信息的内部材料（过程材料、历年文件、
  执行手册、学院文件）。
- **字体**：绘图脚本已内置 macOS 中文字体回退（PingFang SC、Heiti SC、Songti SC 等）。
  docx 文件中指定的是宋体/黑体/英文 Times New Roman，在 Word for Mac 上可正常打开；
  若本机没有对应字体，Word 会自动替换，不影响内容。
- **Git 推送**：首次在 Mac 上 `git push` 时会通过 Git Credential Manager（或系统钥匙串）
  弹出浏览器登录一次 GitHub；不需要把 Token 写进文件。
- **网络**：Windows 上曾因 GitHub 直连受限给本仓库配置了本地代理（仅存在于本机 `.git/config`，
  不会随仓库同步）；Mac 上如能直接访问 GitHub 则无需配置；若需要代理，可执行
  `git config http.proxy http://127.0.0.1:7890`（按实际端口调整）。
- **其他**：任务书与开题报告等含个人信息的内部材料及生成脚本未随仓库分发。

## 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/meta` | 当前模型、类别、特征与指标 |
| GET | `/api/sample?category=any` | 随机取一条测试集样本 |
| POST | `/api/detect` | 单条检测，body: `{"features": {...}}` |
| POST | `/api/detect/csv` | 批量检测（multipart 上传 CSV） |
| POST | `/api/csv/preview` | CSV 解析预览与特征列校验 |
| GET | `/api/models` | 模型列表与当前激活模型 |
| POST | `/api/models/active` | 切换模型，body: `{"id": "gbdt" \| "rf"}` |
| GET | `/api/records?limit=50` | 检测记录 |
| GET | `/api/stats` | 累计检测数、攻击分布与趋势 |

## 技术栈

Python 3.12、scikit-learn 1.9.1、pandas、numpy、imbalanced-learn、matplotlib、
FastAPI、uvicorn、SQLite、原生 HTML/CSS/JavaScript。

## 说明

- 本仓库不包含数据集、原始内部材料与较大的对照模型文件（`model_rf_multi.joblib`），
  克隆后按上述步骤准备数据即可运行实验；系统部署模型 `outputs/experiments/model_final.joblib`
  已在仓库内，可直接启动系统。
- 系统暂未实现用户认证与权限控制，默认仅监听 `127.0.0.1`，适用于实验室与本地演示。
