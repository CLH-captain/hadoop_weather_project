# 大数据模块（期末大作业）

> 普开平台 VM：HDFS / Hive / Spark  
> 本地 Windows：爬虫、清洗脚本、Flask/Vue/MySQL

## 当前进度

- [ ] **Step 0** 普开平台环境验证（hdfs / hive / spark）
- [ ] **Step 1** 本地 Python 统一环境 + 项目骨架
- [ ] **Step 2** 数据清洗 + 上传 HDFS
- [ ] **Step 3** Hive 建表 + 3 项分析
- [ ] **Step 4** Spark 2 项任务
- [ ] **Step 5** 同步 MySQL + 前端展示
- [ ] **Step 6** 文档 + 演示视频

## 目录说明

```
bigdata/
├── hdfs/           HDFS 上传与检查脚本
├── hive/           Hive DDL + 分析 SQL
├── spark/          PySpark 作业
├── scripts/        清洗、同步（大数据专用，待补充）
├── data/           待上传的清洗后数据（本地 staging）
└── docs/           操作说明书
```

环境安装脚本已移至项目根目录 `scripts/`。

## Step 0：普开平台（请先在 VM 里执行）

```bash
# 1. 基础命令是否可用
hdfs version
hive --version
spark-submit --version

# 2. 集群是否在跑
jps

# 3. HDFS 是否可读写
hdfs dfs -ls /
hdfs dfs -mkdir -p /user/你的学号/weather
hdfs dfs -ls /user/你的学号/

# 4. Hive 是否可用
hive -e "show databases;"
```

把以上命令的输出截图或复制到 `docs/platform_env.txt`，后面写文档要用。

## Step 1：本地（项目根目录）

```powershell
powershell -ExecutionPolicy Bypass -File scripts/check_env.ps1
powershell -ExecutionPolicy Bypass -File scripts/setup_venv.ps1
```
