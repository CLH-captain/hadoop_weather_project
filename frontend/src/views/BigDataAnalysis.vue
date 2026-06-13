<template>
  <div class="page">
    <nav class="nav">
      <router-link to="/dashboard" class="back">← 返回大屏</router-link>
      <h2>📡 大数据分析可视化</h2>
      <div class="nav-right">
        <select v-model="city" @change="loadCityCharts" class="sel">
          <option v-for="c in cities" :key="c" :value="c">{{ c }}</option>
        </select>
        <select v-model="season" @change="loadDisaster" class="sel">
          <option value="">全部季节</option>
          <option v-for="s in seasons" :key="s" :value="s">{{ s }}</option>
        </select>
      </div>
    </nav>

    <div class="stats-row" v-if="overview">
      <div class="stat-card" v-for="s in statCards" :key="s.label">
        <div class="stat-val" :style="{ color: s.color }">{{ s.value }}</div>
        <div class="stat-lbl">{{ s.label }}</div>
      </div>
    </div>

    <div class="section-hd"><span class="tag hive">Hive</span> 离线 SQL 分析（3 项任务）</div>
    <div class="charts-grid">
      <div class="chart-card span2">
        <div class="card-title">📈 任务1：城市月度气温趋势（Hive ADS）</div>
        <div ref="chartMonthly" class="chart-box h300"></div>
      </div>
      <div class="chart-card">
        <div class="card-title">⚠️ 任务2：灾害类型分布</div>
        <div ref="chartDisasterType" class="chart-box"></div>
      </div>
      <div class="chart-card">
        <div class="card-title">🌡️ 任务2：灾害日数 TOP 城市</div>
        <div ref="chartDisasterBar" class="chart-box"></div>
      </div>
      <div class="chart-card span2">
        <div class="card-title">💨 任务3：天气分组与 AQI 关联（{{ city }}）</div>
        <div ref="chartAqiCorr" class="chart-box h300"></div>
      </div>
    </div>

    <div class="section-hd"><span class="tag spark">Spark</span> 并行计算（2 项任务）</div>
    <div class="charts-grid">
      <div class="chart-card">
        <div class="card-title">🔥 任务1：极端事件类型占比</div>
        <div ref="chartExtremePie" class="chart-box"></div>
      </div>
      <div class="chart-card">
        <div class="card-title">🏙️ 任务1：极端事件城市 TOP</div>
        <div ref="chartExtremeCity" class="chart-box"></div>
      </div>
      <div class="chart-card span2">
        <div class="card-title">📅 任务1：极端事件月度趋势（P95 + 滑动窗口）</div>
        <div ref="chartExtremeTime" class="chart-box h300"></div>
      </div>
      <div class="chart-card">
        <div class="card-title">🧮 任务2：特征样本 — 季节均温</div>
        <div ref="chartFeatSeason" class="chart-box"></div>
      </div>
      <div class="chart-card">
        <div class="card-title">📊 任务2：特征工程样本量（按月）</div>
        <div ref="chartFeatMonth" class="chart-box"></div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import axios from 'axios'
import * as echarts from 'echarts'

const city = ref('上海')
const season = ref('')
const cities = ref([])
const seasons = ['春', '夏', '秋', '冬']
const overview = ref(null)

const chartMonthly = ref(null)
const chartDisasterType = ref(null)
const chartDisasterBar = ref(null)
const chartAqiCorr = ref(null)
const chartExtremePie = ref(null)
const chartExtremeCity = ref(null)
const chartExtremeTime = ref(null)
const chartFeatSeason = ref(null)
const chartFeatMonth = ref(null)
let instances = []

const BG = '#0f172a'
const TC = '#94a3b8'
const GC = 'rgba(148,163,184,0.08)'
const COLORS = ['#06b6d4', '#10b981', '#f59e0b', '#8b5cf6', '#ef4444', '#ec4899', '#f97316', '#a3e635']
const TT = { backgroundColor: 'rgba(15,23,42,0.95)', borderColor: 'rgba(6,182,212,0.3)', textStyle: { color: '#e2e8f0' } }
const GRID = { left: '3%', right: '4%', bottom: '12%', top: '15%', containLabel: true }

const statCards = computed(() => {
  if (!overview.value) return []
  const o = overview.value
  return [
    { label: '月度趋势记录', value: o.monthly_trend?.toLocaleString(), color: '#06b6d4' },
    { label: '灾害规律记录', value: o.disaster_pattern, color: '#ef4444' },
    { label: '天气-AQI 关联', value: o.weather_aqi_corr, color: '#10b981' },
    { label: '极端事件(Spark)', value: o.extreme_events?.toLocaleString(), color: '#f59e0b' },
    { label: '训练特征(Spark)', value: o.train_features?.toLocaleString(), color: '#8b5cf6' },
    { label: '覆盖城市', value: o.city_count, color: '#ec4899' },
  ]
})

const init = (el) => {
  if (!el) return null
  const c = echarts.init(el)
  instances.push(c)
  return c
}
const xAx = (data) => ({ type: 'category', data, axisLabel: { color: TC, rotate: 35, fontSize: 10 }, axisLine: { lineStyle: { color: GC } } })
const yAx = (name) => ({ type: 'value', name, nameTextStyle: { color: TC }, splitLine: { lineStyle: { color: GC } }, axisLabel: { color: TC } })

const disposeAll = () => { instances.forEach(c => c.dispose()); instances = [] }

const loadOverview = async () => {
  try {
    const res = await axios.get('/api/bigdata/overview')
    if (res.data.status === 'success') overview.value = res.data.data
  } catch (e) { console.error(e) }
}

const loadMonthly = async () => {
  try {
    const res = await axios.get(`/api/bigdata/monthly-trend?city=${city.value}`)
    if (res.data.status !== 'success') return
    const d = res.data.data
    const c = init(chartMonthly.value)
    if (!c) return
    c.setOption({
      backgroundColor: BG, tooltip: { ...TT, trigger: 'axis' },
      legend: { textStyle: { color: TC }, top: 5 },
      grid: GRID,
      xAxis: xAx(d.map(r => r.year_month)),
      yAxis: yAx('温度(°C)'),
      series: [
        { name: '月均最高温', type: 'line', smooth: true, data: d.map(r => r.avg_max_temp), lineStyle: { color: '#ef4444', width: 2 }, itemStyle: { color: '#ef4444' } },
        { name: '月均气温', type: 'line', smooth: true, data: d.map(r => r.avg_temp), lineStyle: { color: '#06b6d4', width: 2 }, itemStyle: { color: '#06b6d4' } },
        { name: '月均最低温', type: 'line', smooth: true, data: d.map(r => r.avg_min_temp), lineStyle: { color: '#8b5cf6', width: 2 }, itemStyle: { color: '#8b5cf6' } },
      ]
    })
  } catch (e) { console.error(e) }
}

const loadDisasterType = async () => {
  try {
    const res = await axios.get('/api/bigdata/disaster-by-type')
    if (res.data.status !== 'success') return
    const d = res.data.data
    const c = init(chartDisasterType.value)
    if (!c) return
    c.setOption({
      backgroundColor: BG, tooltip: { ...TT, trigger: 'item' },
      legend: { orient: 'vertical', right: 5, top: 'center', textStyle: { color: TC, fontSize: 11 } },
      series: [{
        type: 'pie', radius: ['40%', '68%'], center: ['40%', '50%'],
        data: d.map((r, i) => ({ name: r.disaster_type, value: r.total_days, itemStyle: { color: COLORS[i % COLORS.length] } })),
        label: { color: TC, fontSize: 11 }
      }]
    })
  } catch (e) { console.error(e) }
}

const loadDisaster = async () => {
  try {
    const q = season.value ? `?season=${season.value}&limit=12` : '?limit=12'
    const res = await axios.get(`/api/bigdata/disaster-pattern${q}`)
    if (res.data.status !== 'success') return
    const d = res.data.data.slice().reverse()
    const c = init(chartDisasterBar.value)
    if (!c) return
    c.setOption({
      backgroundColor: BG, tooltip: { ...TT, trigger: 'axis' },
      grid: { left: '22%', right: '8%', bottom: '8%', top: '8%', containLabel: false },
      xAxis: { type: 'value', axisLabel: { color: TC }, splitLine: { lineStyle: { color: GC } } },
      yAxis: { type: 'category', data: d.map(r => `${r.city}(${r.season})`), axisLabel: { color: TC, fontSize: 10 }, axisLine: { lineStyle: { color: GC } } },
      series: [{
        type: 'bar', data: d.map(r => r.disaster_days),
        itemStyle: { color: '#ef4444', borderRadius: [0, 4, 4, 0] },
        label: { show: true, position: 'right', color: TC, fontSize: 10 }
      }]
    })
  } catch (e) { console.error(e) }
}

const loadAqiCorr = async () => {
  try {
    const res = await axios.get(`/api/bigdata/weather-aqi-corr?city=${city.value}`)
    if (res.data.status !== 'success') return
    const d = res.data.data
    const seasonsInData = [...new Set(d.map(r => r.season))]
    const groups = [...new Set(d.map(r => r.weather_group))]
    const c = init(chartAqiCorr.value)
    if (!c) return
    c.setOption({
      backgroundColor: BG, tooltip: { ...TT, trigger: 'axis' },
      legend: { textStyle: { color: TC }, top: 5 },
      grid: GRID,
      xAxis: xAx(seasonsInData),
      yAxis: yAx('AQI'),
      series: groups.map((g, i) => ({
        name: g, type: 'bar', barGap: '10%',
        data: seasonsInData.map(s => {
          const row = d.find(r => r.season === s && r.weather_group === g)
          return row ? row.avg_aqi : 0
        }),
        itemStyle: { color: COLORS[i % COLORS.length] }
      }))
    })
  } catch (e) { console.error(e) }
}

const loadExtremeSummary = async () => {
  try {
    const res = await axios.get('/api/bigdata/extreme-events/summary')
    if (res.data.status !== 'success') return
    const { by_city, totals } = res.data.data
    const pie = init(chartExtremePie.value)
    if (pie && totals) {
      pie.setOption({
        backgroundColor: BG, tooltip: { ...TT },
        series: [{
          type: 'pie', radius: '65%', center: ['50%', '55%'],
          data: [
            { name: '极端高温(P95)', value: totals.heat_total || 0, itemStyle: { color: '#ef4444' } },
            { name: '极端灾害(降水)', value: totals.disaster_total || 0, itemStyle: { color: '#06b6d4' } },
          ],
          label: { color: TC }
        }]
      })
    }
    const top = by_city.slice(0, 10).reverse()
    const bar = init(chartExtremeCity.value)
    if (bar) {
      bar.setOption({
        backgroundColor: BG, tooltip: { ...TT, trigger: 'axis' },
        grid: { left: '18%', right: '8%', bottom: '8%', top: '8%' },
        xAxis: { type: 'value', axisLabel: { color: TC }, splitLine: { lineStyle: { color: GC } } },
        yAxis: { type: 'category', data: top.map(r => r.city), axisLabel: { color: TC }, axisLine: { lineStyle: { color: GC } } },
        series: [
          { name: '事件数', type: 'bar', data: top.map(r => r.event_count), itemStyle: { color: '#f59e0b' } },
        ]
      })
    }
  } catch (e) { console.error(e) }
}

const loadExtremeTime = async () => {
  try {
    const res = await axios.get('/api/bigdata/extreme-events/timeline')
    if (res.data.status !== 'success') return
    const d = res.data.data
    const c = init(chartExtremeTime.value)
    if (!c) return
    c.setOption({
      backgroundColor: BG, tooltip: { ...TT, trigger: 'axis' },
      legend: { textStyle: { color: TC }, top: 5 },
      grid: GRID,
      xAxis: xAx(d.map(r => r.month)),
      yAxis: yAx('事件数'),
      series: [
        { name: '极端事件总数', type: 'line', smooth: true, data: d.map(r => r.total), lineStyle: { color: '#f59e0b', width: 2 }, areaStyle: { color: 'rgba(245,158,11,0.1)' } },
        { name: '极端高温', type: 'line', smooth: true, data: d.map(r => r.heat_count), lineStyle: { color: '#ef4444', width: 2 } },
      ]
    })
  } catch (e) { console.error(e) }
}

const loadFeatures = async () => {
  try {
    const res = await axios.get('/api/bigdata/features/summary')
    if (res.data.status !== 'success') return
    const { by_season, by_month } = res.data.data
    const seasonChart = init(chartFeatSeason.value)
    if (seasonChart) {
      seasonChart.setOption({
        backgroundColor: BG, tooltip: { ...TT, trigger: 'axis' },
        legend: { textStyle: { color: TC }, top: 5 },
        grid: GRID,
        xAxis: xAx(by_season.map(r => r.season_name)),
        yAxis: yAx('温度(°C)'),
        series: [
          { name: '7日均最高温', type: 'bar', data: by_season.map(r => r.avg_max_7d), itemStyle: { color: '#06b6d4' } },
          { name: '目标最高温', type: 'bar', data: by_season.map(r => r.avg_target_max), itemStyle: { color: '#ef4444' } },
        ]
      })
    }
    const monthChart = init(chartFeatMonth.value)
    if (monthChart) {
      monthChart.setOption({
        backgroundColor: BG, tooltip: { ...TT, trigger: 'axis' },
        grid: GRID,
        xAxis: xAx(by_month.map(r => r.month)),
        yAxis: yAx('样本数'),
        series: [{
          type: 'bar', data: by_month.map(r => r.cnt),
          itemStyle: { color: '#8b5cf6', borderRadius: [4, 4, 0, 0] }
        }]
      })
    }
  } catch (e) { console.error(e) }
}

const loadCityCharts = () => {
  disposeAll()
  loadMonthly()
  loadAqiCorr()
  loadDisasterType()
  loadDisaster()
  loadExtremeSummary()
  loadExtremeTime()
  loadFeatures()
}

onMounted(async () => {
  await loadOverview()
  try {
    const res = await axios.get('/api/bigdata/cities')
    if (res.data.status === 'success' && res.data.data.length) {
      cities.value = res.data.data
      if (!cities.value.includes(city.value)) city.value = cities.value[0]
    }
  } catch (e) { console.error(e) }
  loadCityCharts()
})
onUnmounted(() => disposeAll())
</script>

<style scoped>
* { margin: 0; padding: 0; box-sizing: border-box }
.page { min-height: 100vh; background: #020917; color: #e2e8f0; font-family: 'Segoe UI', system-ui, sans-serif }
.nav { display: flex; align-items: center; justify-content: space-between; padding: 1rem 1.5rem; background: rgba(15,23,42,0.95); border-bottom: 1px solid rgba(6,182,212,0.2); position: sticky; top: 0; z-index: 10 }
.back { color: #06b6d4; text-decoration: none; font-weight: 600; font-size: .9rem }
.nav h2 { font-size: 1.1rem; font-weight: 700 }
.nav-right { display: flex; gap: .5rem }
.sel { padding: .4rem .8rem; background: var(--form-bg, rgba(30,50,78,0.82)); border: 1px solid rgba(6,182,212,0.28); border-radius: .4rem; color: #e2e8f0; font-size: .85rem; outline: none }
.stats-row { display: grid; grid-template-columns: repeat(6, 1fr); gap: .75rem; padding: 1rem 1rem 0 }
.stat-card { background: rgba(15,23,42,0.8); border: 1px solid rgba(6,182,212,0.15); border-radius: .6rem; padding: .75rem; text-align: center }
.stat-val { font-size: 1.25rem; font-weight: 700 }
.stat-lbl { font-size: .7rem; color: #94a3b8; margin-top: .25rem }
.section-hd { padding: 1rem 1rem .5rem; font-size: .9rem; font-weight: 600; color: #94a3b8 }
.tag { display: inline-block; padding: .15rem .5rem; border-radius: .25rem; font-size: .75rem; margin-right: .5rem }
.tag.hive { background: rgba(6,182,212,0.2); color: #06b6d4 }
.tag.spark { background: rgba(245,158,11,0.2); color: #f59e0b }
.charts-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; padding: .5rem 1rem 1rem }
.chart-card { background: rgba(15,23,42,0.8); border: 1px solid rgba(6,182,212,0.12); border-radius: .75rem; padding: 1rem }
.span2 { grid-column: span 2 }
.card-title { font-size: .85rem; font-weight: 600; color: #94a3b8; margin-bottom: .75rem; padding-bottom: .5rem; border-bottom: 1px solid rgba(6,182,212,0.1) }
.chart-box { height: 240px; width: 100% }
.h300 { height: 300px }
@media (max-width: 900px) {
  .stats-row { grid-template-columns: repeat(3, 1fr) }
  .charts-grid { grid-template-columns: 1fr }
  .span2 { grid-column: span 1 }
}
</style>
