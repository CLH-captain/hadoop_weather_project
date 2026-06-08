# Hadoop 期末大作业

基于 HDFS + Hive + Spark 的气象大数据分析与预测系统（Vue 3 + Flask + MySQL）。

## 项目结构

```
hadoop期末大作业/
├── scripts/            # 环境安装与检查（setup_venv.ps1 / check_env.ps1）
├── requirements.txt    # Python 统一依赖
├── .venv/              # Python 虚拟环境（运行 setup_venv.ps1 后生成）
├── backend/            # Flask API + 机器学习模型
├── bigdata/            # HDFS / Hive / Spark 大数据模块
├── crawler/            # 气象与空气质量数据采集
├── frontend/           # Vue 3 可视化前端
├── docs/
│   └── assignment/     # 期末任务书
└── README.md
```

## 技术栈

| 层级 | 技术 |
|------|------|
| 数据采集 | Python 爬虫 |
| 分布式存储 | HDFS |
| 离线分析 | Hive SQL |
| 并行计算 | PySpark |
| 在线服务 | Flask + MySQL |
| 可视化 | Vue 3 + ECharts |

## 环境要求

- Node.js 18+
- Python 3.11+（项目根目录统一 `.venv`）
- MySQL 8.0
- 普开平台虚拟机（Hadoop / Hive / Spark）

## 快速开始

### 1. Python 环境（项目根目录）

```powershell
powershell -ExecutionPolicy Bypass -File scripts/setup_venv.ps1
powershell -ExecutionPolicy Bypass -File scripts/check_env.ps1
```

若 `.venv` 是从旧项目路径迁移来的，建议先删除 `.venv` 再重新执行 `setup_venv.ps1`。

### 2. 配置

```powershell
cd backend
copy .env.example .env   # 填写 MYSQL_PASSWORD 等
```

### 3. 数据库

```sql
CREATE DATABASE hive_weather_db DEFAULT CHARSET utf8mb4;
```

依次执行 `backend/sql/` 下的脚本：

1. `init_data.sql` — ODS 业务表
2. `init_ads_tables.sql` — ADS 预测/特征表
3. `init_users_table.sql` — 用户表

### 4. 数据导入

```powershell
.\.venv\Scripts\activate
python backend/scripts/import_data.py
python backend/scripts/seed_derived_data.py
python backend/scripts/rebuild_features.py
python backend/scripts/retrain_model.py
python backend/scripts/generate_forecasts.py
```

### 5. 后端

```powershell
.\.venv\Scripts\activate
cd backend
python app.py
```

### 6. 前端

```powershell
cd frontend
npm install
npm run dev
```

### 7. 大数据流水线

详见 [bigdata/README.md](bigdata/README.md)。

## 数据流

```
天气后报网站
    ↓ crawler
本地 CSV 清洗
    ↓ HDFS（待实现）
Hive ODS → Hive SQL 分析 → Spark 复杂计算
    ↓ 同步
MySQL ADS 表 → Flask API → Vue 可视化
```

## 子模块文档

| 模块 | 说明 |
|------|------|
| [backend/README.md](backend/README.md) | REST API、预测模型 |
| [crawler/README.md](crawler/README.md) | 数据采集 |
| [frontend/README.md](frontend/README.md) | 前端页面与路由 |
| [bigdata/README.md](bigdata/README.md) | HDFS / Hive / Spark |
