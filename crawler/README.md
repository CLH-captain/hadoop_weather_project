# Crawler（可选）

从 [天气后报](https://www.tianqihoubao.com/) 爬取历史数据，用于补充 `bigdata/data/raw` 或本地 CSV。

**Web 可视化与 MySQL 的主数据源是 `bigdata/data/warehouse`，不是 crawler 直导。**

## 目录

```
crawler/
├── main.py           # 交互式入口
├── config.json       # 城市列表与爬虫参数
├── spiders/
├── scripts/          # update_latest.py 等
└── data_output/      # 本地 CSV（git 忽略）
```

## 使用（需根目录 .venv）

```powershell
cd crawler
python main.py              # 全量 / 增量爬取
python scripts/update_latest.py --days 7
```

## 与主项目的关系

```
crawler → data_output CSV →（可选）进入 warehouse 加工链
warehouse → clean_overlap → import_warehouse_* → MySQL → 前端
```

数据库配置复用 `backend/.env`（`MYSQL_DATABASE=hadoop_project`）。
