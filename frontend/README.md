# Frontend

Vue 3 + Vite + ECharts 气象可视化前端。

## 启动

```bash
npm install
npm run dev
```

默认 http://localhost:5173 ，API 通过 Vite 代理到 `http://127.0.0.1:5000`。

## 页面路由

| 路径 | 页面 | 主要 API |
|------|------|----------|
| `/login` | 登录注册 | `/api/auth/*` |
| `/dashboard` | 数据大屏 | `/api/data/*`, `/api/realtime/*` |
| `/weather` | 天气分析 | `/api/data/weather/*` |
| `/air-quality` | 空气质量 | `/api/data/air/*` |
| `/bigdata` | 大数据分析 | `/api/bigdata/*` |
| `/industry` | 行业指数 | `/api/data/industry/*` |
| `/prediction` | 预测分析 | `/api/predict/*` |
| `/ai-chat` | AI 问答 | `/api/ai/*` |
| `/realtime` | 实时天气 | `/api/realtime/*` |
| `/warnings` | 预警信息 | `/api/data/warnings` |
| `/query` | 数据查询 | `/api/data/query/*` |
| `/city-rank` | 城市排名 | `/api/data/custom-rank` |
| `/map` | 中国地图 | `/api/data/city/detail` |

## 明日可视化完善建议

- 大屏 `/dashboard`：核对各卡片与图表数据绑定
- `/weather`、`/air-quality`：稀疏城市提示、小时曲线
- `/bigdata`：ADS 图表与 Hive/Spark 结果对齐
- 统一 loading / 空数据 / 错误态

## 构建

```bash
npm run build
npm run preview
```
