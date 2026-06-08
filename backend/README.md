# Backend

Flask + MySQL 气象预测后端。

## 目录结构

```
backend/
├── app.py              # 服务入口
├── config.py           # 统一配置（支持 .env）
├── .env.example        # 环境变量模板
├── routes/             # API 路由
├── models/             # ML 模型 (.pkl，由 retrain_model.py 生成)
├── scripts/            # 离线脚本
└── sql/                # 建表脚本
```

## 配置

```powershell
copy .env.example .env
```

| 变量 | 说明 |
|------|------|
| `MYSQL_PASSWORD` | MySQL 密码（必填） |
| `JWT_SECRET` | 登录 Token 签名密钥 |
| `QWEATHER_API_KEY` | 和风天气 Key（实时天气，可选） |
| `OLLAMA_API_URL` | Ollama 地址（AI 问答，可选） |

## 启动

在项目根目录激活统一虚拟环境后启动：

```powershell
# 项目根目录
.\.venv\Scripts\activate
cd backend
python app.py
```

## 数据库初始化

```sql
-- 按顺序执行 sql/ 目录下脚本
init_data.sql
init_ads_tables.sql
init_users_table.sql
```

## 数据流水线

```powershell
python backend/scripts/import_data.py          # CSV → weather_data
python backend/scripts/import_air_quality.py   # 可选
python backend/scripts/seed_derived_data.py    # 湿度/降水/行业指数
python backend/scripts/rebuild_features.py     # 训练特征
python backend/scripts/retrain_model.py        # 训练模型
python backend/scripts/generate_forecasts.py   # 7天预测入库
python backend/scripts/verify_features.py      # 验证特征表
```

## API 模块

| 前缀 | 说明 |
|------|------|
| `/api/auth` | 注册/登录 |
| `/api/data` | 数据查询与图表 |
| `/api/predict` | 7天预测 |
| `/api/realtime` | 实时天气 |
| `/api/ai` | Ollama 问答 |
| `/api/health` | 健康检查 |
