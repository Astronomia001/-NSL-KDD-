# 网络异常流量检测系统（原型）

基于 NSL-KDD 与机器学习，题目：基于NSL-KDD与机器学习的网络异常流量检测系统设计与实现。

## 目录结构

```
app/
  backend/main.py      FastAPI 后端（模型服务、检测记录、统计）
  frontend/index.html  单页前端（无需构建、无外部依赖）
outputs/experiments/
  model_final.joblib   部署模型（梯度提升树，五分类）
  results.json         全部实验结果
  figures/             论文用图（6 张）
scripts/
  experiment_nslkdd.py 基线对比 + 不平衡处理实验
  train_final_model.py 训练并保存部署模型
  summarize_results.py 生成《实验结果与分析》
  replot.py            重绘图表
```

## 启动

```powershell
cd C:\Users\Administrator\Documents\毕业设计
python -m uvicorn app.backend.main:app --host 127.0.0.1 --port 8010
```

浏览器打开 http://127.0.0.1:8010

## 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | /api/meta | 当前模型信息、40 维特征、指标 |
| GET | /api/sample?category=any | 随机取一条测试集样本（演示用；支持 normal/anomaly/DoS/Probe/R2L/U2R） |
| POST | /api/detect | 单条检测，body: `{"features": {...}}` |
| POST | /api/detect/csv | 批量检测，multipart 上传 CSV（含 40 维特征，可含 label） |
| POST | /api/csv/preview | 上传 CSV 预览：行列数、缺失特征校验、前 5 行 |
| GET | /api/models | 模型列表、指标、当前激活模型 |
| POST | /api/models/active | 切换当前模型，body: `{"id": "gbdt" \| "rf"}` |
| GET | /api/records?limit=50 | 检测记录 |
| GET | /api/stats | 累计检测数、攻击分布、时间趋势 |

## 前端页面

- **检测**：随机载入测试集样本（可选类别）→ 单条检测 → 概率分布；
- **数据导入**：上传 CSV → 解析预览（列校验、前 5 行）→ 批量检测 → 结果汇总与表格；
- **模型管理**：查看可用模型与指标，切换当前激活模型（梯度提升树 / 随机森林）。

## 说明

- 模型：HistGradientBoostingClassifier，五分类，KDDTest+ 准确率 0.7824、宏 F1 0.5680、U2R 召回 0.3134。
- 输入特征为剔除 `num_outbound_cmds` 后的 40 维，CSV 列名需与特征名一致。
- 检测记录存于 `outputs/detections.db`（SQLite），可删除该文件重置记录。
