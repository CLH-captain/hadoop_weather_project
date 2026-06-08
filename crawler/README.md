# Crawler

从 [天气后报](https://www.tianqihoubao.com/) 爬取历史天气与空气质量数据。

## 目录结构

```
crawler/
├── main.py              # 交互式入口
├── config.py            # 路径与数据库配置（复用 backend）
├── config.json          # 爬虫参数与城市列表
├── spiders/             # 爬虫核心
├── scripts/             # 运维脚本
├── utils/
├── data_output/         # 输出 CSV（git 忽略，本地保留）
├── logs/                # 运行日志
└── backup/              # CSV 自动备份
```

## 快速开始

使用项目根目录统一虚拟环境：

```powershell
# 项目根目录
.\.venv\Scripts\activate
cd crawler
```

### 全量爬取（首次）

```powershell
python main.py
# 选 2 → 爬取所有城市天气 → 选 5 → 合并数据
```

### 增量更新（日常）

```powershell
python scripts/update_latest.py           # 最近 30 天
python scripts/update_latest.py --days 7  # 最近 7 天
python scripts/update_latest.py --rollback
```

### 同步到 backend

```powershell
python backend/scripts/import_data.py
python backend/scripts/seed_derived_data.py
python backend/scripts/rebuild_features.py
python backend/scripts/retrain_model.py
python backend/scripts/generate_forecasts.py
```

## 配置

- 城市列表、爬虫延迟等：编辑 `config.json`
- 数据库密码：编辑 `backend/.env`（crawler 自动复用 backend 配置）
