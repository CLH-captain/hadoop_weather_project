<template>
  <div class="page">
    <nav class="nav">
      <router-link to="/dashboard" class="back">← 返回大屏</router-link>
      <h2>🌤️ 天气分析</h2>
      <div class="nav-right">
        <select v-model="city" @change="loadAll" class="sel">
          <option v-for="c in cities" :key="c" :value="c">{{ c }}</option>
        </select>
        <input v-model="hourlyStart" type="date" class="sel" @change="loadHourly">
        <span class="sep">~</span>
        <input v-model="hourlyEnd" type="date" class="sel" @change="loadHourly">
      </div>
    </nav>
    <div v-if="sparseWarning" class="sparse-banner">
      ⚠️ 该城市原始气象数据不足（仅 {{ sparseWeatherDays }} 天记录），图表仅供参考
    </div>
    <div class="charts-grid">
      <div class="chart-card span2">
        <div class="card-title">⏱️ 小时级气温曲线（warehouse 原始小时数据）</div>
        <div v-if="hourlyHint" class="hint">{{ hourlyHint }}</div>
        <div ref="chartHourly" class="chart-box h300"></div>
      </div>
      <div class="chart-card span2">
        <div class="card-title">📈 温度趋势分析（月均值）</div>
        <div ref="chartTemp" class="chart-box h300"></div>
      </div>
      <div class="chart-card">
        <div class="card-title">🌧️ 月降水量统计</div>
        <div ref="chartPrecip" class="chart-box"></div>
      </div>
      <div class="chart-card">
        <div class="card-title">💧 湿度变化趋势</div>
        <div ref="chartHumidity" class="chart-box"></div>
      </div>
      <div class="chart-card">
        <div class="card-title">🌀 天气类型分布</div>
        <div ref="chartType" class="chart-box"></div>
      </div>
      <div class="chart-card">
        <div class="card-title">🌪️ 风向分布玫瑰图</div>
        <div ref="chartWind" class="chart-box"></div>
      </div>
      <div class="chart-card span2">
        <div class="card-title">🏙️ 多城市均温对比（近12月）</div>
        <div ref="chartCity" class="chart-box h300"></div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import axios from 'axios'
import * as echarts from 'echarts'

const city = ref('上海')
const cities = ref([])
const chartTemp = ref(null)
const chartPrecip = ref(null)
const chartHumidity = ref(null)
const chartType = ref(null)
const chartWind = ref(null)
const chartCity = ref(null)
const chartHourly = ref(null)
const hourlyStart = ref('')
const hourlyEnd = ref('')
const hourlyHint = ref('')
const sparseCities = ref({})
let instances = []

const sparseWeatherDays = computed(() => sparseCities.value[city.value] ?? 0)
const sparseWarning = computed(() => city.value in sparseCities.value)

const BG = '#0f172a'
const TC = '#94a3b8'
const GC = 'rgba(148,163,184,0.08)'
const COLORS = ['#06b6d4','#10b981','#f59e0b','#8b5cf6','#ef4444','#ec4899','#f97316','#a3e635']
const TT = { backgroundColor:'rgba(15,23,42,0.95)', borderColor:'rgba(6,182,212,0.3)', textStyle:{ color:'#e2e8f0' } }
const GRID = { left:'3%', right:'4%', bottom:'10%', top:'15%', containLabel:true }

const init = (el) => {
  const c = echarts.init(el)
  instances.push(c)
  return c
}

const xAxis = (data) => ({ type:'category', data, axisLabel:{ color:TC, rotate:30, fontSize:11 }, axisLine:{ lineStyle:{ color:GC } }, splitLine:{ show:false } })
const yAxis = (name) => ({ type:'value', name, nameTextStyle:{ color:TC }, splitLine:{ lineStyle:{ color:GC } }, axisLabel:{ color:TC } })

const loadAll = () => {
  instances.forEach(c => c.dispose())
  instances = []
  loadTemp()
  loadPrecip()
  loadHumidity()
  loadType()
  loadWind()
  loadCityComp()
  loadHourly()
}

const loadHourly = async () => {
  if (!hourlyStart.value || !hourlyEnd.value) return
  try {
    const res = await axios.get('/api/data/weather/hourly', {
      params: { city: city.value, start: hourlyStart.value, end: hourlyEnd.value }
    })
    if (res.data.status !== 'success') {
      hourlyHint.value = res.data.message || '小时数据未就绪'
      return
    }
    hourlyHint.value = ''
    const d = res.data.data
    const c = init(chartHourly.value)
    c.setOption({
      backgroundColor: BG,
      tooltip: { ...TT, trigger: 'axis' },
      grid: GRID,
      xAxis: xAxis(d.map(r => r.label)),
      yAxis: yAxis('温度(°C)'),
      series: [{
        name: '气温', type: 'line', smooth: true, showSymbol: false,
        data: d.map(r => r.temp_c),
        lineStyle: { color: '#f97316', width: 2 },
        areaStyle: { color: 'rgba(249,115,22,0.12)' }
      }]
    })
  } catch (e) {
    hourlyHint.value = '小时数据未导入，请在后端运行 import_warehouse_hourly.py --weather'
  }
}

const loadTemp = async () => {
  try {
    const res = await axios.get(`/api/data/weather/trend?city=${city.value}`)
    if (res.data.status !== 'success') return
    const d = res.data.data
    const c = init(chartTemp.value)
    c.setOption({
      backgroundColor: BG,
      tooltip: { ...TT, trigger:'axis' },
      legend: { textStyle:{ color:TC }, top:5 },
      grid: GRID,
      xAxis: xAxis(d.map(r => r.month)),
      yAxis: yAxis('温度(°C)'),
      series: [
        { name:'最高温', type:'line', smooth:true, data:d.map(r=>r.avg_max), lineStyle:{ color:'#ef4444',width:2 }, itemStyle:{ color:'#ef4444' }, areaStyle:{ color:'rgba(239,68,68,0.07)' } },
        { name:'平均温', type:'line', smooth:true, data:d.map(r=>r.avg_temp), lineStyle:{ color:'#06b6d4',width:2 }, itemStyle:{ color:'#06b6d4' }, areaStyle:{ color:'rgba(6,182,212,0.07)' } },
        { name:'最低温', type:'line', smooth:true, data:d.map(r=>r.avg_min), lineStyle:{ color:'#8b5cf6',width:2 }, itemStyle:{ color:'#8b5cf6' }, areaStyle:{ color:'rgba(139,92,246,0.07)' } }
      ]
    })
  } catch(e){}
}

const loadPrecip = async () => {
  try {
    const res = await axios.get(`/api/data/weather/precipitation?city=${city.value}`)
    if (res.data.status !== 'success') return
    const d = res.data.data
    const c = init(chartPrecip.value)
    c.setOption({
      backgroundColor: BG,
      tooltip: { ...TT, trigger:'axis' },
      legend: { textStyle:{ color:TC }, top:5 },
      grid: GRID,
      xAxis: xAxis(d.map(r=>r.month)),
      yAxis: [yAxis('降水量(mm)'), { type:'value', name:'雨天数', nameTextStyle:{ color:TC }, axisLabel:{ color:TC }, splitLine:{ show:false } }],
      series: [
        { name:'月降水量', type:'bar', data:d.map(r=>r.total), barMaxWidth:25,
          itemStyle:{ color: new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color:'#06b6d4'},{offset:1,color:'rgba(6,182,212,0.15)'}]) } },
        { name:'雨天数', type:'line', yAxisIndex:1, smooth:true, data:d.map(r=>r.rainy_days), lineStyle:{ color:'#8b5cf6',width:2 }, itemStyle:{ color:'#8b5cf6' } }
      ]
    })
  } catch(e){}
}

const loadHumidity = async () => {
  try {
    const res = await axios.get(`/api/data/weather/trend?city=${city.value}`)
    if (res.data.status !== 'success') return
    const d = res.data.data
    const c = init(chartHumidity.value)
    c.setOption({
      backgroundColor: BG,
      tooltip: { ...TT, trigger:'axis' },
      grid: GRID,
      xAxis: xAxis(d.map(r=>r.month)),
      yAxis: { ...yAxis('湿度(%)'), min:0, max:100 },
      series: [{ name:'平均湿度', type:'line', smooth:true, data:d.map(r=>r.avg_humidity),
        lineStyle:{ color:'#10b981',width:2 }, itemStyle:{ color:'#10b981' },
        areaStyle:{ color: new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color:'rgba(16,185,129,0.4)'},{offset:1,color:'rgba(16,185,129,0.02)'}]) }
      }]
    })
  } catch(e){}
}

const loadType = async () => {
  try {
    const res = await axios.get(`/api/data/weather/type-distribution?city=${city.value}`)
    if (res.data.status !== 'success') return
    const d = res.data.data
    const c = init(chartType.value)
    c.setOption({
      backgroundColor: BG,
      tooltip: { ...TT, trigger:'item', formatter:'{b}: {c}天 ({d}%)' },
      legend: { orient:'vertical', right:10, top:'center', textStyle:{ color:TC } },
      series: [{ type:'pie', radius:['38%','68%'], center:['40%','50%'],
        data: d.map((r,i) => ({ name:r.weather_type, value:r.count, itemStyle:{ color:COLORS[i%COLORS.length] } })),
        label:{ color:TC, fontSize:11 },
        emphasis:{ itemStyle:{ shadowBlur:10, shadowColor:'rgba(6,182,212,0.4)' } }
      }]
    })
  } catch(e){}
}

const loadWind = async () => {
  try {
    const res = await axios.get(`/api/data/weather/wind-distribution?city=${city.value}`)
    if (res.data.status !== 'success') return
    const d = res.data.data
    const c = init(chartWind.value)
    c.setOption({
      backgroundColor: BG,
      tooltip: { ...TT },
      angleAxis: { type:'category', data:d.map(r=>r.wind_direction), axisLabel:{ color:TC, fontSize:10 } },
      radiusAxis: { axisLabel:{ color:TC }, splitLine:{ lineStyle:{ color:GC } } },
      polar: { center:['50%','55%'], radius:'65%' },
      series: [{ type:'bar', data:d.map(r=>r.count), coordinateSystem:'polar', name:'频次',
        itemStyle:{ color: new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color:'#8b5cf6'},{offset:1,color:'#06b6d4'}]) } }]
    })
  } catch(e){}
}

const loadCityComp = async () => {
  try {
    const res = await axios.get('/api/data/weather/city-compare')
    if (res.data.status !== 'success') return
    const d = res.data.data
    const cityList = [...new Set(d.map(r=>r.city))]
    const monthList = [...new Set(d.map(r=>r.month))].sort().slice(-12)
    const c = init(chartCity.value)
    c.setOption({
      backgroundColor: BG,
      tooltip: { ...TT, trigger:'axis' },
      legend: { textStyle:{ color:TC }, top:5 },
      grid: GRID,
      xAxis: xAxis(monthList),
      yAxis: yAxis('均温(°C)'),
      series: cityList.map((ct,i) => ({
        name: ct, type:'line', smooth:true,
        data: monthList.map(m => { const row=d.find(r=>r.city===ct&&r.month===m); return row?row.avg_temp:null }),
        lineStyle:{ color:COLORS[i%COLORS.length], width:2 },
        itemStyle:{ color:COLORS[i%COLORS.length] }
      }))
    })
  } catch(e){}
}

onMounted(async () => {
  try {
    const res = await axios.get('/api/data/cities')
    if (res.data.status === 'success') cities.value = res.data.data
    const sparse = await axios.get('/api/data/weather/sparse-cities')
    if (sparse.data.status === 'success') {
      sparseCities.value = Object.fromEntries(
        sparse.data.data.map(r => [r.city, r.weather_days])
      )
    }
    const ov = await axios.get('/api/data/overview')
    if (ov.data.status === 'success' && ov.data.data.date_to) {
      hourlyEnd.value = String(ov.data.data.date_to).slice(0, 10)
      const end = new Date(hourlyEnd.value)
      end.setDate(end.getDate() - 6)
      hourlyStart.value = end.toISOString().slice(0, 10)
    }
  } catch(e){}
  loadAll()
})

onUnmounted(() => instances.forEach(c => c.dispose()))
</script>

<style scoped>
*{margin:0;padding:0;box-sizing:border-box}
.page{min-height:100vh;background:#020917;color:#e2e8f0;font-family:'Segoe UI',system-ui,sans-serif}
.nav{display:flex;align-items:center;justify-content:space-between;padding:1rem 1.5rem;background:rgba(15,23,42,0.95);border-bottom:1px solid rgba(6,182,212,0.2);position:sticky;top:0;z-index:10}
.back{color:#06b6d4;text-decoration:none;font-weight:600;font-size:.9rem;transition:color .2s}
.back:hover{color:#a5f3fc}
.nav h2{font-size:1.1rem;font-weight:700}
.nav-right{display:flex;align-items:center;gap:.75rem}
.sel{padding:.4rem .8rem;background:rgba(15,23,42,0.9);border:1px solid rgba(6,182,212,0.3);border-radius:.4rem;color:#e2e8f0;font-size:.85rem;cursor:pointer;outline:none;color-scheme:dark}
.sep{color:#64748b;font-size:.85rem}
.hint{font-size:.75rem;color:#f59e0b;margin-bottom:.5rem}
.sparse-banner{margin:0 1rem;padding:.65rem 1rem;background:rgba(245,158,11,0.12);border:1px solid rgba(245,158,11,0.35);border-radius:.5rem;color:#fbbf24;font-size:.85rem;line-height:1.5}
.charts-grid{display:grid;grid-template-columns:1fr 1fr;gap:1rem;padding:1rem}
.chart-card{background:rgba(15,23,42,0.8);border:1px solid rgba(6,182,212,0.12);border-radius:.75rem;padding:1rem;transition:border-color .3s}
.chart-card:hover{border-color:rgba(6,182,212,0.35)}
.span2{grid-column:span 2}
.card-title{font-size:.85rem;font-weight:600;color:#94a3b8;margin-bottom:.75rem;padding-bottom:.5rem;border-bottom:1px solid rgba(6,182,212,0.1)}
.chart-box{height:240px;width:100%}
.h300{height:300px}
@media(max-width:768px){.charts-grid{grid-template-columns:1fr}.span2{grid-column:span 1}}
</style>
