# Frontend

Vue 3 + Vite + ECharts 气象可视化前端。

## 启动

```bash
npm install
npm run dev
```

默认 http://localhost:5173 ，API 通过 Vite 代理转发到 `http://127.0.0.1:5000`。

## 页面路由

| 路径 | 页面 | 主要 API |
|------|------|----------|
| `/login` | 登录注册 | `/api/auth/*` |
| `/dashboard` | 数据大屏 | `/api/data/*`, `/api/realtime/*`, `/api/predict/*` |
| `/weather` | 天气分析 | `/api/data/weather/*` |
| `/air-quality` | 空气质量 | `/api/data/air/*` |
| `/industry` | 行业指数 | `/api/data/industry/*` |
| `/prediction` | 预测分析 | `/api/predict/*` |
| `/ai-chat` | AI 问答 | `/api/ai/*` |
| `/realtime` | 实时天气 | `/api/realtime/now` |
| `/warnings` | 预警信息 | `/api/data/warnings` |
| `/query` | 数据查询 | `/api/data/query/*` |
| `/city-rank` | 城市排名 | `/api/data/custom-rank` |
| `/map` | 中国地图 | `/api/data/city/detail`, `/api/data/realtime` |

## 认证

登录后 Token 存于 `localStorage`，`main.js` 中 axios 拦截器自动附加 `Authorization` 头。

## 构建

```bash
npm run build
npm run preview
```

生产部署时需将 `/api` 反向代理到后端，或配置 `VITE_API_BASE`（如后续引入）。
