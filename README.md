# Hadoop 期末大作业

基于 HDFS + Hive + Spark 的气象大数据分析与预测系统（Vue 3 + Flask + MySQL）。

## 项目结构

```
hadoop期末大作业/
├── backend/            # Flask API、ML 模型、MySQL 导入脚本
├── frontend/           # Vue 3 + ECharts 可视化
├── bigdata/            # HDFS / Hive / Spark 大数据流水线
├── crawler/            # 可选：历史数据爬虫（非 MySQL 主数据源）
├── scripts/            # setup_venv.ps1 / check_env.ps1
├── docs/assignment/    # 任务书
└── requirements.txt    # Python 统一依赖（根目录 .venv）
```

## 技术栈

| 层级 | 技术 |
|------|------|
| 数据源 | `bigdata/data/warehouse`（清洗后 42 城交集） |
| 分布式 | HDFS + Hive SQL + PySpark |
| 在线库 | MySQL 13 表（日级 + 小时级 + ADS） |
| 服务 | Flask REST API |
| 前端 | Vue 3 + Vite + ECharts |

## 快速开始

### 1. 环境

```powershell
powershell -ExecutionPolicy Bypass -File scripts/setup_venv.ps1
powershell -ExecutionPolicy Bypass -File scripts/check_env.ps1
```

### 2. 配置 MySQL

```powershell
cd backend
copy .env.example .env   # 填写 MYSQL_PASSWORD、JWT_SECRET
```

```sql
CREATE DATABASE hadoop_project DEFAULT CHARSET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

依次执行 `backend/sql/`：

1. `init_data.sql` — 日级 ODS 表
2. `init_ads_tables.sql` — ADS / 预测表
3. `init_users_table.sql` — 用户表
4. `init_hourly_tables.sql` — 小时表（也可由导入脚本自动创建）

### 3. 数据入库（Web 可视化数据源）

```powershell
# 项目根目录，已激活 .venv
python backend/scripts/import_warehouse_daily.py          # 日级气象 + 空气
python backend/scripts/import_warehouse_hourly.py --weather  # 小时级（可选）
python backend/scripts/seed_derived_data.py               # 行业指数
python backend/scripts/import_bigdata_exports.py          # Hive/Spark → ADS 表
python backend/scripts/rebuild_features.py                # 预测特征
python backend/scripts/retrain_model.py                   # 训练模型
python backend/scripts/generate_forecasts.py              # 7 日预测
```

若需从 warehouse 重新清洗 CSV：

```powershell
python backend/scripts/clean_overlap_data.py
# 再执行上面的 import_warehouse_* 步骤
```

### 4. 启动服务

```powershell
# 后端
cd backend && python app.py

# 前端（新终端）
cd frontend && npm install && npm run dev
```

- 前端：http://localhost:5173  
- 后端：http://127.0.0.1:5000  

### 5. 大数据 VM 流水线（答辩/报告用）

详见 [bigdata/docs/操作说明书.md](bigdata/docs/操作说明书.md) 与 [bigdata/README.md](bigdata/README.md)。

## 数据流

```
Quotsoft 原始数据 → warehouse/dwd
        ↓ clean_overlap_data.py
   clean/overlap（42 城 CSV）
        ↓ import_warehouse_*.py
      MySQL（Web 直接查询，无 cache 表）
        ↓
   Flask API → Vue 可视化

Hive VM / Spark VM → 分析 CSV → import_bigdata_exports.py → ads_* 表
```

## 子模块文档

| 模块 | 说明 |
|------|------|
| [backend/README.md](backend/README.md) | API、脚本、数据库 |
| [frontend/README.md](frontend/README.md) | 页面路由 |
| [bigdata/README.md](bigdata/README.md) | HDFS / Hive / Spark |
| [crawler/README.md](crawler/README.md) | 可选爬虫（补 raw 数据） |

## 项目状态

- MySQL：13 表，日级 / 小时级数据已入库；42 城交集，稀疏城市前端有提示
- 前端：大屏、实时地图、气象/空气/行业分析、预测、预警、AI 问答、查询、排名
- 后端：Flask REST API；`/api/forecast` 在线预测；`/api/realtime` 和风天气；`/api/ai` 多 LLM 适配
- 大数据：HDFS + Hive + Spark 流水线，结果经 `import_bigdata_exports.py` 导入 ADS 表
