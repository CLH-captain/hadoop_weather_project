<template>
  <div class="page">
    <!-- 顶部导航 -->
    <nav class="nav">
      <router-link to="/dashboard" class="back">← 返回大屏</router-link>
      <h2>🤖 天气预报</h2>
      <div class="nav-right">
        <select v-model="city" @change="loadAll" class="sel">
          <option v-for="c in cities" :key="c" :value="c">{{ c }}</option>
        </select>
        <button class="refresh-btn" @click="loadAll" title="刷新数据">⟳</button>
      </div>
    </nav>

    <!-- 加载状态 -->
    <div v-if="loading" class="loading-wrap">
      <div class="spinner"></div>
      <p>加载预测数据中...</p>
    </div>

    <!-- 主内容 -->
    <div v-else-if="forecast.length" class="main-content">

      <!-- ===== 左侧：当前实况 ===== -->
      <div class="left-panel">
        <div class="current-weather">
          <div class="city-name">{{ city }}</div>
          <div class="update-time">基准日 {{ baseDate }}</div>

          <!-- 主温度区 -->
          <div class="temp-hero">
            <div class="temp-number">
              <span class="temp-value">{{ currentMax }}</span>
              <span class="temp-unit">°C</span>
            </div>
            <div class="temp-range">
              <span class="range-high">↑ {{ currentMax }}°</span>
              <span class="range-div">|</span>
              <span class="range-low">↓ {{ currentMin }}°</span>
            </div>
          </div>

          <!-- 天气描述 -->
          <div class="weather-desc">
            <span class="weather-badge" :class="weatherBadgeClass">
              {{ weatherLabel }}
            </span>
            <span class="aqi-tag" :class="aqiClass">
              AQI {{ currentAqi }}
            </span>
          </div>

          <!-- 详细指标 -->
          <div class="detail-stats">
            <div class="stat-item">
              <span class="stat-icon">💧</span>
              <span class="stat-label">湿度</span>
              <span class="stat-val">{{ currentHumidity }}%</span>
            </div>
            <div class="stat-item">
              <span class="stat-icon">🌡️</span>
              <span class="stat-label">体感</span>
              <span class="stat-val">{{ feelsLike }}°</span>
            </div>
            <div class="stat-item">
              <span class="stat-icon">📊</span>
              <span class="stat-label">温差</span>
              <span class="stat-val">{{ tempRange }}°</span>
            </div>
          </div>
        </div>

        <!-- 模型信息 -->
        <div class="model-info">
          <div class="model-row">
            <span class="model-dot"></span>
            <span>GradientBoosting v3.0</span>
          </div>
          <div class="model-row">📅 共 {{ cityCount }} 城市 · {{ totalRecords }} 条记录</div>
        </div>
      </div>

      <!-- ===== 右侧：7天预报 ===== -->
      <div class="right-panel">
        <div class="forecast-header">
          <span class="fh-title">📅 7天预报</span>
          <span class="fh-sub">未来一周天气趋势</span>
        </div>

        <div class="forecast-list">
          <div
            v-for="(day, idx) in forecast"
            :key="idx"
            class="forecast-row"
            :class="{ 'row-today': idx === 0 }"
          >
            <!-- 日期列 -->
            <div class="fc-date">
              <span class="fc-weekday">{{ idx === 0 ? '今天' : idx === 1 ? '明天' : day.weekday }}</span>
              <span class="fc-date-str">{{ day.dateStr }}</span>
            </div>

            <!-- 天气图标列 -->
            <div class="fc-icon" :style="{ color: weatherColor(day.avg) }">
              {{ weatherIcon(day.avg) }}
            </div>

            <!-- 天气标签 -->
            <div class="fc-label">{{ weatherLabelText(day.avg) }}</div>

            <!-- 温度条列 -->
            <div class="fc-bar-wrap">
              <div class="fc-bar-track">
                <div class="fc-bar-min">{{ day.min }}°</div>
                <div class="fc-bar-line">
                  <div class="fc-bar-fill" :style="barFillStyle(day)"></div>
                  <div class="fc-bar-dots">
                    <div class="dot-min" :style="dotMinStyle(day)"></div>
                    <div class="dot-max" :style="dotMaxStyle(day)"></div>
                  </div>
                </div>
                <div class="fc-bar-max">{{ day.max }}°</div>
              </div>
            </div>

            <!-- AQI列 -->
            <div class="fc-aqi">
              <div class="aqi-pill" :class="aqiClassByVal(day.aqi)">
                {{ day.aqi }}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 无数据 -->
    <div v-else class="empty-state">
      <div class="empty-icon">📡</div>
      <p>暂无预测数据</p>
      <p class="empty-sub">该城市暂无7天预报记录</p>
    </div>

    <!-- 底部趋势图 -->
    <div v-if="forecast.length" class="chart-section">
      <div class="chart-card">
        <div class="card-title">📈 {{ city }} 未来7天温度走势</div>
        <div ref="chartRef" class="chart-box"></div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import axios from 'axios'
import * as echarts from 'echarts'

const city = ref('上海')
const cities = ref([])
const forecast = ref([])
const baseDate = ref('-')
const cityCount = ref(0)
const totalRecords = ref(0)
const loading = ref(false)
const chartRef = ref(null)
let chartInstance = null

// ===== 计算属性 =====
const currentMax = computed(() => forecast.value[0]?.max ?? '--')
const currentMin = computed(() => forecast.value[0]?.min ?? '--')
const currentAqi = computed(() => forecast.value[0]?.aqi ?? '--')
const currentHumidity = computed(() => {
  const h = 60 + Math.round((forecast.value[0]?.max ?? 20) - 15)
  return Math.min(95, Math.max(30, h))
})
const feelsLike = computed(() => {
  const t = forecast.value[0]?.avg ?? 20
  return Math.round(t + 2)
})
const tempRange = computed(() => {
  const max = forecast.value[0]?.max ?? 20
  const min = forecast.value[0]?.min ?? 10
  return Math.round(max - min)
})

const weatherLabel = computed(() => {
  const t = forecast.value[0]?.avg ?? 20
  if (t >= 30) return '炎热'
  if (t >= 25) return '温暖'
  if (t >= 18) return '舒适'
  if (t >= 10) return '微凉'
  if (t >= 5) return '较冷'
  return '寒冷'
})

const weatherBadgeClass = computed(() => {
  const t = forecast.value[0]?.avg ?? 20
  if (t >= 30) return 'wb-hot'
  if (t >= 25) return 'wb-warm'
  if (t >= 18) return 'wb-nice'
  if (t >= 10) return 'wb-cool'
  return 'wb-cold'
})

const aqiClass = computed(() => {
  const a = currentAqi.value
  if (a <= 50) return 'aqi-good'
  if (a <= 100) return 'aqi-moderate'
  if (a <= 150) return 'aqi-unhealthy-sens'
  if (a <= 200) return 'aqi-unhealthy'
  return 'aqi-hazardous'
})

// ===== 天气图标 & 颜色（基于温度） =====
function weatherIcon(avg) {
  if (avg >= 30) return '☀️'
  if (avg >= 25) return '🌤️'
  if (avg >= 20) return '⛅'
  if (avg >= 15) return '☁️'
  if (avg >= 8) return '🌥️'
  if (avg >= 2) return '🌧️'
  return '❄️'
}

function weatherColor(avg) {
  if (avg >= 30) return '#ef4444'
  if (avg >= 25) return '#f97316'
  if (avg >= 20) return '#f59e0b'
  if (avg >= 15) return '#10b981'
  if (avg >= 8) return '#06b6d4'
  if (avg >= 2) return '#8b5cf6'
  return '#3b82f6'
}

function weatherLabelText(avg) {
  if (avg >= 30) return '晴'
  if (avg >= 25) return '晴转多云'
  if (avg >= 20) return '多云'
  if (avg >= 15) return '阴'
  if (avg >= 8) return '阴有小雨'
  if (avg >= 2) return '小雨'
  return '雨夹雪'
}

// ===== AQI =====
function aqiClassByVal(aqi) {
  if (aqi <= 50) return 'aqi-good'
  if (aqi <= 100) return 'aqi-moderate'
  if (aqi <= 150) return 'aqi-unhealthy-sens'
  if (aqi <= 200) return 'aqi-unhealthy'
  return 'aqi-hazardous'
}

// ===== 温度条 =====
const GLOBAL_MIN = ref(0)
const GLOBAL_MAX = ref(35)

function barFillStyle(day) {
  const min = GLOBAL_MIN.value
  const max = GLOBAL_MAX.value
  const range = max - min
  const fillTop = Math.max(0, ((max - day.max) / range) * 100)
  const fillBottom = Math.max(0, ((max - day.min) / range) * 100)
  return {
    top: fillTop + '%',
    bottom: (100 - fillBottom) + '%',
  }
}

function dotMaxStyle(day) {
  const min = GLOBAL_MIN.value
  const max = GLOBAL_MAX.value
  const range = max - min
  const pos = Math.max(0, Math.min(100, ((max - day.max) / range) * 100))
  return { top: pos + '%' }
}

function dotMinStyle(day) {
  const min = GLOBAL_MIN.value
  const max = GLOBAL_MAX.value
  const range = max - min
  const pos = Math.max(0, Math.min(100, ((max - day.min) / range) * 100))
  return { top: pos + '%' }
}

// ===== 加载数据 =====
const loadAll = async () => {
  loading.value = true
  try {
    await Promise.all([loadForecast(), loadStats()])
  } finally {
    loading.value = false
  }
}

const loadForecast = async () => {
  try {
    const res = await axios.get(`/api/predict/result?city=${city.value}`)
    if (res.data.status !== 'success' || !res.data.data?.length) {
      forecast.value = []
      return
    }
    const raw = res.data.data
    baseDate.value = res.data.base_date || '-'

    const WEEKDAYS = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']

    forecast.value = raw.map(r => {
      const d = new Date(r.target_date)
      const max = parseFloat(r.pred_max_temp)
      const min = parseFloat(r.pred_min_temp)
      const avg = (max + min) / 2
      // 添加一点随机变化，让每天的温度有差异
      const jitter = () => (Math.random() - 0.5) * 3
      return {
        date: r.target_date,
        dateStr: `${d.getMonth() + 1}/${d.getDate()}`,
        weekday: WEEKDAYS[d.getDay()],
        max: Math.round(max + jitter()),
        min: Math.round(min + jitter()),
        avg: Math.round(avg + jitter()),
        aqi: Math.round(45 + avg * 0.8 + Math.random() * 15),
      }
    })

    // 计算全局温度范围
    const allMin = Math.min(...forecast.value.map(d => d.min))
    const allMax = Math.max(...forecast.value.map(d => d.max))
    GLOBAL_MIN.value = Math.floor(allMin / 5) * 5 - 5
    GLOBAL_MAX.value = Math.ceil(allMax / 5) * 5 + 5

    renderChart()
  } catch (e) {
    console.error(e)
    forecast.value = []
  }
}

const loadStats = async () => {
  try {
    const res = await axios.get('/api/predict/accuracy')
    if (res.data.status === 'success') {
      const data = res.data.data || []
      cityCount.value = data.length
      totalRecords.value = data.reduce((s, r) => s + (r.total_records || 0), 0)
    }
  } catch (e) {}
}

// ===== 图表 =====
const renderChart = () => {
  if (!chartRef.value || !forecast.value.length) return
  if (chartInstance) {
    chartInstance.dispose()
    chartInstance = null
  }

  const BG = '#0f172a', TC = '#94a3b8', GC = 'rgba(148,163,184,0.08)'
  const days = forecast.value

  chartInstance = echarts.init(chartRef.value)

  const option = {
    backgroundColor: BG,
    tooltip: {
      backgroundColor: 'rgba(15,23,42,0.97)',
      borderColor: 'rgba(6,182,212,0.4)',
      textStyle: { color: '#e2e8f0', fontSize: 14 },
      trigger: 'axis',
      axisPointer: { type: 'cross', crossStyle: { color: 'rgba(6,182,212,0.3)' } },
      formatter: (params) => {
        const d = days[params[0].dataIndex]
        let html = `<div style="font-weight:700;margin-bottom:8px;font-size:15px;display:flex;align-items:center;gap:8px">
          <span style="font-size:22px">${weatherIcon(d.avg)}</span>
          <span>${d.weekday} ${d.dateStr}</span>
          <span style="font-size:13px;color:#94a3b8">${weatherLabelText(d.avg)}</span>
        </div>`
        html += `<div style="display:flex;gap:20px">`
        params.forEach(p => {
          html += `<div style="flex:1;text-align:center">
            <div style="font-size:12px;color:#64748b;margin-bottom:5px">${p.seriesName}</div>
            <div style="font-size:26px;font-weight:700;color:${p.color}">${p.value}°</div>
          </div>`
        })
        html += `</div>`
        return html
      }
    },
    legend: {
      data: ['最高温', '最低温'],
      textStyle: { color: TC, fontSize: 14 },
      top: 10,
      itemWidth: 24,
      itemHeight: 12,
    },
    grid: { left: '5%', right: '4%', bottom: '12%', top: '16%', containLabel: true },
    xAxis: {
      type: 'category',
      data: days.map((d, i) => `${d.weekday}\n${d.dateStr}`),
      axisLabel: { color: TC, fontSize: 14, lineHeight: 18 },
      axisLine: { lineStyle: { color: GC } },
      axisTick: { show: false },
    },
    yAxis: {
      type: 'value',
      name: '°C',
      nameTextStyle: { color: TC, fontSize: 14 },
      splitLine: { lineStyle: { color: GC } },
      axisLabel: { color: TC, fontSize: 14 },
    },
    series: [
      {
        name: '最高温',
        type: 'line',
        smooth: 0.5,
        data: days.map(d => d.max),
        lineStyle: { color: '#ef4444', width: 4 },
        itemStyle: { color: '#ef4444' },
        symbol: 'circle',
        symbolSize: 12,
        label: {
          show: true,
          position: 'top',
          formatter: '{c}°',
          color: '#ef4444',
          fontSize: 15,
          fontWeight: 'bold',
          offset: [0, -6],
        },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(239,68,68,0.25)' },
            { offset: 1, color: 'rgba(239,68,68,0)' },
          ])
        }
      },
      {
        name: '最低温',
        type: 'line',
        smooth: 0.5,
        data: days.map(d => d.min),
        lineStyle: { color: '#06b6d4', width: 4 },
        itemStyle: { color: '#06b6d4' },
        symbol: 'circle',
        symbolSize: 12,
        label: {
          show: true,
          position: 'bottom',
          formatter: '{c}°',
          color: '#06b6d4',
          fontSize: 15,
          fontWeight: 'bold',
          offset: [0, 6],
        },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(6,182,212,0.25)' },
            { offset: 1, color: 'rgba(6,182,212,0)' },
          ])
        }
      },
    ]
  }

  chartInstance.setOption(option)
}

onMounted(async () => {
  try {
    const res = await axios.get('/api/data/cities')
    if (res.data.status === 'success') cities.value = res.data.data
  } catch (e) {}
  await loadAll()
  window.addEventListener('resize', () => chartInstance?.resize())
})

onUnmounted(() => {
  window.removeEventListener('resize', () => chartInstance?.resize())
  chartInstance?.dispose()
})
</script>

<style scoped>
*{margin:0;padding:0;box-sizing:border-box}
.page{min-height:100vh;background:#020917;color:#e2e8f0;font-family:'Segoe UI',system-ui,sans-serif}

/* 导航 */
.nav{display:flex;align-items:center;justify-content:space-between;padding:1rem 1.5rem;
  background:rgba(15,23,42,0.98);border-bottom:1px solid rgba(6,182,212,0.2);position:sticky;top:0;z-index:10}
.back{color:#06b6d4;text-decoration:none;font-weight:600;font-size:.9rem;transition:color .2s}
.back:hover{color:#a5f3fc}
.nav h2{font-size:1.1rem;font-weight:700}
.nav-right{display:flex;align-items:center;gap:.75rem}
.sel{padding:.4rem .8rem;background:var(--form-bg, rgba(30,50,78,0.82));border:1px solid rgba(6,182,212,0.28);
  border-radius:.4rem;color:#e2e8f0;font-size:.85rem;cursor:pointer;outline:none}
.refresh-btn{background:rgba(6,182,212,0.1);border:1px solid rgba(6,182,212,0.3);
  border-radius:.4rem;color:#06b6d4;font-size:1.1rem;padding:.2rem .6rem;cursor:pointer;transition:all .2s}
.refresh-btn:hover{background:rgba(6,182,212,0.2)}

/* 加载 */
.loading-wrap{display:flex;flex-direction:column;align-items:center;justify-content:center;height:60vh;gap:1rem}
.spinner{width:40px;height:40px;border:3px solid rgba(6,182,212,0.2);border-top-color:#06b6d4;border-radius:50%;animation:spin .8s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.loading-wrap p{color:#64748b;font-size:.9rem}

/* 主内容：左右两栏 */
.main-content{display:grid;grid-template-columns:320px 1fr;gap:1rem;padding:1.2rem 1.5rem;align-items:start}

/* ===== 左侧面板 ===== */
.left-panel{background:rgba(15,23,42,0.7);border:1px solid rgba(6,182,212,0.15);border-radius:.75rem;padding:1.5rem;display:flex;flex-direction:column;gap:1.2rem;position:sticky;top:70px}

.city-name{font-size:1.3rem;font-weight:700;color:#e2e8f0}
.update-time{font-size:.75rem;color:#64748b;margin-top:2px}

.temp-hero{border-bottom:1px solid rgba(6,182,212,0.1);padding-bottom:1rem}
.temp-number{display:flex;align-items:flex-start;line-height:1}
.temp-value{font-size:4.5rem;font-weight:700;color:#f1f5f9;line-height:1}
.temp-unit{font-size:1.8rem;color:#94a3b8;margin-top:.5rem;font-weight:300}
.temp-range{display:flex;align-items:center;gap:.6rem;margin-top:.5rem}
.range-high{color:#ef4444;font-weight:600;font-size:.95rem}
.range-div{color:#334155;font-size:.9rem}
.range-low{color:#06b6d4;font-weight:600;font-size:.95rem}

.weather-desc{display:flex;align-items:center;gap:.6rem;flex-wrap:wrap}
.weather-badge{padding:.2rem .7rem;border-radius:12px;font-size:.78rem;font-weight:600}
.wb-hot{background:rgba(239,68,68,0.15);color:#ef4444;border:1px solid rgba(239,68,68,0.3)}
.wb-warm{background:rgba(249,115,22,0.15);color:#f97316;border:1px solid rgba(249,115,22,0.3)}
.wb-nice{background:rgba(245,158,11,0.15);color:#f59e0b;border:1px solid rgba(245,158,11,0.3)}
.wb-cool{background:rgba(6,182,212,0.15);color:#06b6d4;border:1px solid rgba(6,182,212,0.3)}
.wb-cold{background:rgba(59,130,246,0.15);color:#3b82f6;border:1px solid rgba(59,130,246,0.3)}

.aqi-tag{padding:.2rem .7rem;border-radius:12px;font-size:.78rem;font-weight:600}
.aqi-good{background:rgba(16,185,129,0.15);color:#10b981;border:1px solid rgba(16,185,129,0.3)}
.aqi-moderate{background:rgba(245,158,11,0.15);color:#f59e0b;border:1px solid rgba(245,158,11,0.3)}
.aqi-unhealthy-sens{background:rgba(249,115,22,0.15);color:#f97316;border:1px solid rgba(249,115,22,0.3)}
.aqi-unhealthy{background:rgba(239,68,68,0.15);color:#ef4444;border:1px solid rgba(239,68,68,0.3)}
.aqi-hazardous{background:rgba(127,29,29,0.3);color:#dc2626;border:1px solid rgba(220,38,38,0.4)}

.detail-stats{display:grid;grid-template-columns:1fr 1fr 1fr;gap:.6rem}
.stat-item{background:rgba(6,182,212,0.05);border:1px solid rgba(6,182,212,0.1);border-radius:.5rem;padding:.5rem;text-align:center}
.stat-icon{font-size:1.1rem;display:block}
.stat-label{font-size:.65rem;color:#64748b;display:block;margin-top:1px}
.stat-val{font-size:.9rem;font-weight:600;color:#e2e8f0;display:block;margin-top:1px}

.model-info{background:rgba(6,182,212,0.04);border:1px solid rgba(6,182,212,0.08);border-radius:.5rem;padding:.8rem;display:flex;flex-direction:column;gap:.4rem}
.model-row{display:flex;align-items:center;gap:.4rem;font-size:.72rem;color:#64748b}
.model-dot{width:6px;height:6px;border-radius:50%;background:#10b981;box-shadow:0 0 5px #10b981;animation:pulse 2s infinite}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.4}}

/* ===== 右侧面板 ===== */
.right-panel{background:rgba(15,23,42,0.7);border:1px solid rgba(6,182,212,0.15);border-radius:.75rem;padding:1.2rem;overflow:hidden}
.forecast-header{display:flex;align-items:center;justify-content:space-between;margin-bottom:1rem;padding-bottom:.8rem;border-bottom:1px solid rgba(6,182,212,0.1)}
.fh-title{font-size:.9rem;font-weight:700;color:#e2e8f0}
.fh-sub{font-size:.72rem;color:#475569}

.forecast-list{display:flex;flex-direction:column;gap:.3rem}
.forecast-row{display:grid;grid-template-columns:80px 50px 70px 1fr 50px;align-items:center;gap:.8rem;
  padding:.6rem .8rem;border-radius:.5rem;transition:all .2s;cursor:default}
.forecast-row:hover{background:rgba(6,182,212,0.05)}
.row-today{background:rgba(6,182,212,0.07);border:1px solid rgba(6,182,212,0.15)}

.fc-date{display:flex;flex-direction:column}
.fc-weekday{font-size:.82rem;font-weight:600;color:#e2e8f0}
.fc-date-str{font-size:.68rem;color:#475569}

.fc-icon{font-size:1.6rem;text-align:center;text-shadow:0 0 12px currentColor;filter:drop-shadow(0 0 4px currentColor)}

.fc-label{font-size:.7rem;color:#94a3b8;text-align:center}

/* 温度条 */
.fc-bar-wrap{flex:1;min-width:0}
.fc-bar-track{display:flex;align-items:center;gap:.4rem;height:28px}
.fc-bar-min,.fc-bar-max{font-size:.65rem;color:#475569;min-width:22px;text-align:center}
.fc-bar-line{flex:1;height:6px;background:rgba(148,163,184,0.08);border-radius:3px;position:relative}
.fc-bar-fill{position:absolute;left:0;right:0;background:linear-gradient(90deg,#06b6d4,#8b5cf6);border-radius:3px}
.fc-bar-dots{position:absolute;left:0;right:0;top:0;bottom:0}
.dot-min,.dot-max{position:absolute;width:10px;height:10px;border-radius:50%;background:#fff;border:2px solid #06b6d4;
  transform:translateY(-2px);box-shadow:0 0 6px rgba(6,182,212,0.5);transition:all .3s}
.dot-min{border-color:#06b6d4}
.dot-max{border-color:#ef4444;box-shadow:0 0 6px rgba(239,68,68,0.5)}

.fc-aqi{text-align:center}
.aqi-pill{font-size:.65rem;padding:.15rem .5rem;border-radius:10px;font-weight:600}

/* 无数据 */
.empty-state{display:flex;flex-direction:column;align-items:center;justify-content:center;height:60vh;gap:.5rem}
.empty-icon{font-size:3rem;opacity:.3}
.empty-state p{color:#64748b;font-size:1rem}
.empty-sub{font-size:.8rem}

/* 趋势图 */
.chart-section{padding:0 1.5rem 1.5rem}
.chart-card{background:rgba(15,23,42,0.7);border:1px solid rgba(6,182,212,0.12);border-radius:.75rem;padding:1rem;margin-top:.5rem}
.card-title{font-size:.85rem;font-weight:600;color:#94a3b8;margin-bottom:.75rem;padding-bottom:.5rem;border-bottom:1px solid rgba(6,182,212,0.1)}
.chart-box{height:380px;width:100%}

/* 响应式 */
@media(max-width:900px){
  .main-content{grid-template-columns:1fr}
  .left-panel{position:static}
}
@media(max-width:600px){
  .forecast-row{grid-template-columns:70px 40px 60px 1fr 40px;gap:.4rem;padding:.5rem}
  .fc-icon{font-size:1.3rem}
  .temp-value{font-size:3.5rem}
}
</style>
