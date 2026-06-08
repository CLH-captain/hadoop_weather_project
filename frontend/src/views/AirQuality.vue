<template>
  <div class="page">
    <nav class="nav">
      <router-link to="/dashboard" class="back">← 返回大屏</router-link>
      <h2>💨 空气质量分析</h2>
      <div class="nav-right">
        <select v-model="city" @change="loadAll" class="sel">
          <option v-for="c in cities" :key="c" :value="c">{{ c }}</option>
        </select>
      </div>
    </nav>
    <div class="charts-grid">
      <div class="chart-card span2">
        <div class="card-title">📊 AQI 及主要污染物月度趋势</div>
        <div ref="chartTrend" class="chart-box h300"></div>
      </div>
      <div class="chart-card">
        <div class="card-title">🥧 空气质量等级分布</div>
        <div ref="chartLevel" class="chart-box"></div>
      </div>
      <div class="chart-card">
        <div class="card-title">🏭 各污染物年均值对比</div>
        <div ref="chartPoll" class="chart-box"></div>
      </div>
      <div class="chart-card span2">
        <div class="card-title">🏙️ 城市 AQI 排名（年均值，越低越好）</div>
        <div ref="chartRank" class="chart-box h300"></div>
      </div>
      <div class="chart-card span2">
        <div class="card-title">🔬 多城市污染物雷达对比</div>
        <div ref="chartRadar" class="chart-box h340"></div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import axios from 'axios'
import * as echarts from 'echarts'

const city = ref('上海')
const cities = ref([])
const chartTrend = ref(null)
const chartLevel = ref(null)
const chartPoll = ref(null)
const chartRank = ref(null)
const chartRadar = ref(null)
let instances = []

const BG = '#0f172a'
const TC = '#94a3b8'
const GC = 'rgba(148,163,184,0.08)'
const COLORS = ['#06b6d4','#10b981','#f59e0b','#8b5cf6','#ef4444','#ec4899','#f97316','#a3e635']
const TT = { backgroundColor:'rgba(15,23,42,0.95)', borderColor:'rgba(6,182,212,0.3)', textStyle:{ color:'#e2e8f0' } }
const GRID = { left:'3%', right:'4%', bottom:'10%', top:'15%', containLabel:true }

const init = (el) => { const c = echarts.init(el); instances.push(c); return c }
const xAx = (data) => ({ type:'category', data, axisLabel:{ color:TC, rotate:30, fontSize:11 }, axisLine:{ lineStyle:{ color:GC } }, splitLine:{ show:false } })
const yAx = (name) => ({ type:'value', name, nameTextStyle:{ color:TC }, splitLine:{ lineStyle:{ color:GC } }, axisLabel:{ color:TC } })

const loadAll = () => {
  instances.forEach(c => c.dispose()); instances = []
  loadTrend(); loadLevel(); loadPoll(); loadRank(); loadRadar()
}

const loadTrend = async () => {
  try {
    const res = await axios.get(`/api/data/air/trend?city=${city.value}`)
    if (res.data.status !== 'success') return
    const d = res.data.data
    const c = init(chartTrend.value)
    c.setOption({
      backgroundColor: BG,
      tooltip: { ...TT, trigger:'axis' },
      legend: { textStyle:{ color:TC }, top:5 },
      grid: GRID,
      xAxis: xAx(d.map(r => r.month)),
      yAxis: [
        yAx('AQI / 浓度'),
        { type:'value', name:'NO₂/SO₂', nameTextStyle:{ color:TC }, axisLabel:{ color:TC }, splitLine:{ show:false } }
      ],
      series: [
        { name:'AQI', type:'line', smooth:true, data:d.map(r=>r.avg_aqi), lineStyle:{ color:'#06b6d4', width:3 }, itemStyle:{ color:'#06b6d4' }, areaStyle:{ color:'rgba(6,182,212,0.1)' } },
        { name:'PM2.5', type:'line', smooth:true, data:d.map(r=>r.avg_pm25), lineStyle:{ color:'#ef4444', width:2 }, itemStyle:{ color:'#ef4444' } },
        { name:'PM10', type:'line', smooth:true, data:d.map(r=>r.avg_pm10), lineStyle:{ color:'#f59e0b', width:2 }, itemStyle:{ color:'#f59e0b' } },
        { name:'NO₂', type:'bar', yAxisIndex:1, data:d.map(r=>r.avg_no2), barMaxWidth:12, itemStyle:{ color:'rgba(139,92,246,0.6)' } },
        { name:'SO₂', type:'bar', yAxisIndex:1, data:d.map(r=>r.avg_so2), barMaxWidth:12, itemStyle:{ color:'rgba(236,72,153,0.6)' } }
      ]
    })
  } catch(e){}
}

const loadLevel = async () => {
  try {
    const res = await axios.get(`/api/data/air/level-distribution?city=${city.value}`)
    if (res.data.status !== 'success') return
    const d = res.data.data
    const colorMap = { '优':'#10b981','良':'#06b6d4','轻度污染':'#f59e0b','中度污染':'#f97316','重度污染':'#ef4444','严重污染':'#7f1d1d' }
    const c = init(chartLevel.value)
    c.setOption({
      backgroundColor: BG,
      tooltip: { ...TT, trigger:'item', formatter:'{b}: {c}天 ({d}%)' },
      legend: { orient:'vertical', right:5, top:'center', textStyle:{ color:TC, fontSize:11 } },
      series: [{
        type:'pie', radius:['35%','68%'], center:['38%','52%'],
        data: d.map(r => ({ name:r.level, value:r.count, itemStyle:{ color: colorMap[r.level] || '#94a3b8' } })),
        label:{ color:TC, fontSize:11 },
        emphasis:{ itemStyle:{ shadowBlur:10 } }
      }]
    })
  } catch(e){}
}

const loadPoll = async () => {
  try {
    const res = await axios.get('/api/data/air/pollutant-compare')
    if (res.data.status !== 'success') return
    const d = res.data.data.slice(0,10)
    const c = init(chartPoll.value)
    c.setOption({
      backgroundColor: BG,
      tooltip: { ...TT, trigger:'axis', axisPointer:{ type:'shadow' } },
      legend: { textStyle:{ color:TC }, top:5 },
      grid: GRID,
      xAxis: { ...xAx(d.map(r=>r.city)), axisLabel:{ color:TC, rotate:25, fontSize:10 } },
      yAxis: yAx('浓度(μg/m³)'),
      series: [
        { name:'PM2.5', type:'bar', stack:'poll', data:d.map(r=>r.avg_pm25), itemStyle:{ color:'#ef4444' } },
        { name:'PM10', type:'bar', stack:'poll', data:d.map(r=>r.avg_pm10), itemStyle:{ color:'#f59e0b' } },
        { name:'NO₂', type:'bar', stack:'poll', data:d.map(r=>r.avg_no2), itemStyle:{ color:'#8b5cf6' } },
        { name:'SO₂', type:'bar', stack:'poll', data:d.map(r=>r.avg_so2), itemStyle:{ color:'#ec4899' } }
      ]
    })
  } catch(e){}
}

const loadRank = async () => {
  try {
    const res = await axios.get('/api/data/air/city-rank')
    if (res.data.status !== 'success') return
    const d = res.data.data
    const c = init(chartRank.value)
    c.setOption({
      backgroundColor: BG,
      tooltip: { ...TT, trigger:'axis', axisPointer:{ type:'shadow' } },
      grid: { left:'10%', right:'5%', bottom:'5%', top:'10%', containLabel:true },
      xAxis: yAx('AQI均值'),
      yAxis: { type:'category', data:d.map(r=>r.city).reverse(), axisLabel:{ color:TC, fontSize:11 } },
      series: [{
        type:'bar', data: d.map((r,i) => ({ value:r.avg_aqi, itemStyle:{ color: r.avg_aqi<=50?'#10b981':r.avg_aqi<=100?'#06b6d4':r.avg_aqi<=150?'#f59e0b':'#ef4444' } })).reverse(),
        barMaxWidth:20,
        label:{ show:true, position:'right', color:TC, fontSize:11, formatter:(p)=>`${p.value}` }
      }]
    })
  } catch(e){}
}

const loadRadar = async () => {
  try {
    const res = await axios.get('/api/data/air/pollutant-compare')
    if (res.data.status !== 'success') return
    const d = res.data.data.slice(0,6)
    const maxPM25 = Math.max(...d.map(r=>r.avg_pm25))
    const maxPM10 = Math.max(...d.map(r=>r.avg_pm10))
    const maxNO2 = Math.max(...d.map(r=>r.avg_no2))
    const maxSO2 = Math.max(...d.map(r=>r.avg_so2))
    const maxCO = Math.max(...d.map(r=>r.avg_co))
    const maxO3 = Math.max(...d.map(r=>r.avg_o3))
    const c = init(chartRadar.value)
    c.setOption({
      backgroundColor: BG,
      legend: { textStyle:{ color:TC }, top:5 },
      tooltip: { ...TT },
      radar: {
        indicator: [
          { name:'PM2.5', max: maxPM25*1.2 },
          { name:'PM10', max: maxPM10*1.2 },
          { name:'NO₂', max: maxNO2*1.2 },
          { name:'SO₂', max: maxSO2*1.2 },
          { name:'CO', max: maxCO*1.2 },
          { name:'O₃', max: maxO3*1.2 }
        ],
        axisName:{ color:TC },
        splitLine:{ lineStyle:{ color:GC } },
        axisLine:{ lineStyle:{ color:GC } }
      },
      series: [{
        type:'radar',
        data: d.map((r,i) => ({
          name: r.city,
          value: [r.avg_pm25, r.avg_pm10, r.avg_no2, r.avg_so2, r.avg_co, r.avg_o3],
          lineStyle:{ color:COLORS[i%COLORS.length], width:2 },
          areaStyle:{ color:`${COLORS[i%COLORS.length]}22` },
          itemStyle:{ color:COLORS[i%COLORS.length] }
        }))
      }]
    })
  } catch(e){}
}

onMounted(async () => {
  try {
    const res = await axios.get('/api/data/cities')
    if (res.data.status === 'success') cities.value = res.data.data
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
.sel{padding:.4rem .8rem;background:rgba(15,23,42,0.9);border:1px solid rgba(6,182,212,0.3);border-radius:.4rem;color:#e2e8f0;font-size:.85rem;cursor:pointer;outline:none}
.charts-grid{display:grid;grid-template-columns:1fr 1fr;gap:1rem;padding:1rem}
.chart-card{background:rgba(15,23,42,0.8);border:1px solid rgba(6,182,212,0.12);border-radius:.75rem;padding:1rem;transition:border-color .3s}
.chart-card:hover{border-color:rgba(6,182,212,0.35)}
.span2{grid-column:span 2}
.card-title{font-size:.85rem;font-weight:600;color:#94a3b8;margin-bottom:.75rem;padding-bottom:.5rem;border-bottom:1px solid rgba(6,182,212,0.1)}
.chart-box{height:240px;width:100%}
.h300{height:300px}
.h340{height:340px}
@media(max-width:768px){.charts-grid{grid-template-columns:1fr}.span2{grid-column:span 1}}
</style>
