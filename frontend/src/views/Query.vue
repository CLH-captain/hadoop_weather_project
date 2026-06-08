<template>
  <div class="page">
    <nav class="nav">
      <router-link to="/dashboard" class="back">← 返回大屏</router-link>
      <h2>🔍 历史数据查询</h2>
      <div></div>
    </nav>
    <div class="query-layout">
      <!-- 左侧查询面板 -->
      <div class="query-panel">
        <div class="panel-title">🎛️ 查询条件</div>
        <div class="form-row">
          <label>城市</label>
          <select v-model="form.city" class="sel">
            <option v-for="c in cities" :key="c" :value="c">{{ c }}</option>
          </select>
        </div>
        <div class="form-row">
          <label>类型</label>
          <div class="type-btns">
            <button :class="{active:form.type==='weather'}" @click="form.type='weather'">🌤 天气</button>
            <button :class="{active:form.type==='air'}" @click="form.type='air'">💨 空气</button>
          </div>
        </div>
        <div class="form-row">
          <label>开始</label>
          <input type="date" v-model="form.start" class="inp" />
        </div>
        <div class="form-row">
          <label>结束</label>
          <input type="date" v-model="form.end" class="inp" />
        </div>
        <div class="quick-ranges">
          <span class="qr-lbl">快速：</span>
          <button v-for="r in ranges" :key="r.label" class="qr-btn" @click="setRange(r)">{{ r.label }}</button>
        </div>
        <button @click="doQuery" :disabled="loading" class="search-btn">
          {{ loading ? '查询中...' : '🔍 开始查询' }}
        </button>
        <div v-if="resultStats.length" class="result-summary">
          <div class="rs-item" v-for="s in resultStats" :key="s.label">
            <div class="rs-val" :style="{color:s.color}">{{ s.value }}</div>
            <div class="rs-lbl">{{ s.label }}</div>
          </div>
        </div>
      </div>

      <!-- 右侧结果 -->
      <div class="result-area">
        <div v-if="!result.length && !loading" class="empty-state">
          <div class="es-icon">🔍</div>
          <p>选择城市和时间范围，开始查询</p>
        </div>
        <div v-if="result.length">
          <div class="charts-row">
            <div class="chart-card">
              <div class="card-title">{{ form.type==='weather' ? '📈 温度趋势' : '📊 AQI趋势' }}</div>
              <div ref="chartMain" class="chart-box"></div>
            </div>
            <div class="chart-card">
              <div class="card-title">{{ form.type==='weather' ? '💧 湿度 & 降水' : '🏭 污染物' }}</div>
              <div ref="chartSub" class="chart-box"></div>
            </div>
          </div>
          <div class="table-wrap">
            <div class="table-hd">
              <span>📋 数据明细（共 {{ result.length }} 条）</span>
              <button @click="exportCSV" class="export-btn">⬇ 导出CSV</button>
            </div>
            <div class="table-scroll">
              <table>
                <thead><tr><th v-for="col in tableCols" :key="col.key">{{ col.label }}</th></tr></thead>
                <tbody>
                  <tr v-for="row in pagedResult" :key="row.date" class="data-row">
                    <td v-for="col in tableCols" :key="col.key">
                      <span :class="getTagClass(col.key, row[col.key])">{{ row[col.key] ?? '-' }}</span>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div class="pg">
              <button :disabled="page===1" @click="page--">‹</button>
              <span>{{ page }} / {{ totalPages }}</span>
              <button :disabled="page===totalPages" @click="page++">›</button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import axios from 'axios'
import * as echarts from 'echarts'

const route = useRoute()

const cities = ref([])
const form = ref({ city:'上海', type:'weather', start:'2024-01-01', end:'2024-12-31' })
const result = ref([])
const loading = ref(false)
const page = ref(1)
const PAGE_SIZE = 20
const chartMain = ref(null)
const chartSub = ref(null)
let instances = []

const BG='#0f172a',TC='#94a3b8',GC='rgba(148,163,184,0.08)'
const TT={ backgroundColor:'rgba(15,23,42,0.95)', borderColor:'rgba(6,182,212,0.3)', textStyle:{ color:'#e2e8f0' } }
const GRID={ left:'3%', right:'4%', bottom:'12%', top:'12%', containLabel:true }

const ranges=[
  {label:'近1月',days:30},{label:'近3月',days:90},
  {label:'近半年',days:180},{label:'近1年',days:365},
  {label:'近3年',days:1095},{label:'全部',days:2000}
]

const setRange=(r)=>{
  const end=new Date('2026-03-13'),start=new Date(end)
  start.setDate(start.getDate()-r.days)
  form.value.end=end.toISOString().slice(0,10)
  form.value.start=start.toISOString().slice(0,10)
}

const totalPages=computed(()=>Math.max(1,Math.ceil(result.value.length/PAGE_SIZE)))
const pagedResult=computed(()=>result.value.slice((page.value-1)*PAGE_SIZE,page.value*PAGE_SIZE))

const weatherCols=[
  {key:'date',label:'日期'},{key:'day_weather',label:'天气'},
  {key:'max_temp',label:'最高°C'},{key:'min_temp',label:'最低°C'},
  {key:'avg_temp',label:'均温°C'},{key:'humidity',label:'湿度%'},
  {key:'precipitation',label:'降水mm'},{key:'wind_direction',label:'风向'}
]
const airCols=[
  {key:'date',label:'日期'},{key:'aqi',label:'AQI'},
  {key:'air_quality',label:'等级'},{key:'pm25',label:'PM2.5'},
  {key:'pm10',label:'PM10'},{key:'no2',label:'NO₂'},
  {key:'so2',label:'SO₂'},{key:'o3',label:'O₃'}
]
const tableCols=computed(()=>form.value.type==='weather'?weatherCols:airCols)

const resultStats=computed(()=>{
  if(!result.value.length) return []
  if(form.value.type==='weather'){
    const temps=result.value.map(r=>r.avg_temp).filter(Boolean)
    const rains=result.value.filter(r=>(r.precipitation||0)>0)
    return [
      {label:'查询天数',value:result.value.length+'天',color:'#06b6d4'},
      {label:'平均温度',value:temps.length?(temps.reduce((a,b)=>a+b,0)/temps.length).toFixed(1)+'°C':'-',color:'#f59e0b'},
      {label:'最高温',value:Math.max(...result.value.map(r=>r.max_temp||0))+'°C',color:'#ef4444'},
      {label:'最低温',value:Math.min(...result.value.map(r=>r.min_temp||99))+'°C',color:'#8b5cf6'},
      {label:'雨天数',value:rains.length+'天',color:'#10b981'},
      {label:'总降水',value:rains.reduce((a,r)=>a+(r.precipitation||0),0).toFixed(1)+'mm',color:'#06b6d4'}
    ]
  } else {
    const aqis=result.value.map(r=>r.aqi).filter(Boolean)
    return [
      {label:'查询天数',value:result.value.length+'天',color:'#06b6d4'},
      {label:'平均AQI',value:aqis.length?(aqis.reduce((a,b)=>a+b,0)/aqis.length).toFixed(1):'-',color:'#f59e0b'},
      {label:'最高AQI',value:aqis.length?Math.max(...aqis):'-',color:'#ef4444'},
      {label:'最低AQI',value:aqis.length?Math.min(...aqis):'-',color:'#10b981'},
      {label:'优良天',value:result.value.filter(r=>['优','良'].includes(r.air_quality)).length+'天',color:'#10b981'},
      {label:'污染天',value:result.value.filter(r=>(r.aqi||0)>100).length+'天',color:'#ef4444'}
    ]
  }
})

const getTagClass=(key,val)=>{
  if(!val) return ''
  if(key==='air_quality'){const m={'优':'tg','良':'tm','轻度污染':'tl','中度污染':'th','重度污染':'ts','严重污染':'ts'};return m[val]||''}
  if(key==='day_weather'){if(val.includes('暴')||val.includes('大雨')||val.includes('大雪'))return 'th';if(val.includes('雨')||val.includes('雪'))return 'tl';if(val.includes('晴'))return 'tg';return 'tm'}
  return ''
}

const mkChart=(el)=>{const c=echarts.init(el);instances.push(c);return c}

const drawCharts=()=>{
  instances.forEach(c=>c.dispose());instances=[]
  const d=result.value
  if(!d.length) return
  const useMonthly=d.length>120
  const byMonth={}
  d.forEach(r=>{const m=r.date.slice(0,7);if(!byMonth[m])byMonth[m]=[];byMonth[m].push(r)})
  const months=Object.keys(byMonth).sort()
  const avg=(arr,key)=>+(arr.reduce((s,r)=>s+(parseFloat(r[key])||0),0)/arr.length).toFixed(1)
  const xData=useMonthly?months:d.map(r=>r.date)

  if(form.value.type==='weather'){
    const maxT=useMonthly?months.map(m=>avg(byMonth[m],'max_temp')):d.map(r=>r.max_temp)
    const minT=useMonthly?months.map(m=>avg(byMonth[m],'min_temp')):d.map(r=>r.min_temp)
    const avgT=useMonthly?months.map(m=>avg(byMonth[m],'avg_temp')):d.map(r=>r.avg_temp)
    const c1=mkChart(chartMain.value)
    c1.setOption({backgroundColor:BG,tooltip:{...TT,trigger:'axis'},legend:{textStyle:{color:TC},top:5},grid:GRID,
      xAxis:{type:'category',data:xData,axisLabel:{color:TC,rotate:30,fontSize:10},axisLine:{lineStyle:{color:GC}}},
      yAxis:{type:'value',name:'°C',nameTextStyle:{color:TC},splitLine:{lineStyle:{color:GC}},axisLabel:{color:TC}},
      series:[
        {name:'最高温',type:'line',smooth:true,data:maxT,lineStyle:{color:'#ef4444',width:2},itemStyle:{color:'#ef4444'},symbol:'none'},
        {name:'均温',type:'line',smooth:true,data:avgT,lineStyle:{color:'#06b6d4',width:2},itemStyle:{color:'#06b6d4'},symbol:'none',areaStyle:{color:'rgba(6,182,212,0.06)'}},
        {name:'最低温',type:'line',smooth:true,data:minT,lineStyle:{color:'#8b5cf6',width:2},itemStyle:{color:'#8b5cf6'},symbol:'none'}
      ]})
    const hum=useMonthly?months.map(m=>avg(byMonth[m],'humidity')):d.map(r=>r.humidity)
    const pre=useMonthly?months.map(m=>avg(byMonth[m],'precipitation')):d.map(r=>r.precipitation)
    const c2=mkChart(chartSub.value)
    c2.setOption({backgroundColor:BG,tooltip:{...TT,trigger:'axis'},legend:{textStyle:{color:TC},top:5},grid:GRID,
      xAxis:{type:'category',data:xData,axisLabel:{color:TC,rotate:30,fontSize:10},axisLine:{lineStyle:{color:GC}}},
      yAxis:[{type:'value',name:'湿度%',nameTextStyle:{color:TC},splitLine:{lineStyle:{color:GC}},axisLabel:{color:TC}},
             {type:'value',name:'降水mm',nameTextStyle:{color:TC},axisLabel:{color:TC},splitLine:{show:false}}],
      series:[
        {name:'湿度',type:'line',smooth:true,data:hum,lineStyle:{color:'#10b981',width:2},itemStyle:{color:'#10b981'},symbol:'none',areaStyle:{color:'rgba(16,185,129,0.08)'}},
        {name:'降水',type:'bar',yAxisIndex:1,data:pre,barMaxWidth:8,itemStyle:{color:'rgba(6,182,212,0.6)'}}
      ]})
  } else {
    const aqiD=useMonthly?months.map(m=>avg(byMonth[m],'aqi')):d.map(r=>r.aqi)
    const pm25D=useMonthly?months.map(m=>avg(byMonth[m],'pm25')):d.map(r=>r.pm25)
    const c1=mkChart(chartMain.value)
    c1.setOption({backgroundColor:BG,tooltip:{...TT,trigger:'axis'},legend:{textStyle:{color:TC},top:5},grid:GRID,
      xAxis:{type:'category',data:xData,axisLabel:{color:TC,rotate:30,fontSize:10},axisLine:{lineStyle:{color:GC}}},
      yAxis:{type:'value',name:'AQI',nameTextStyle:{color:TC},splitLine:{lineStyle:{color:GC}},axisLabel:{color:TC}},
      series:[
        {name:'AQI',type:'line',smooth:true,data:aqiD,lineStyle:{color:'#06b6d4',width:2},itemStyle:{color:'#06b6d4'},symbol:'none',areaStyle:{color:'rgba(6,182,212,0.08)'}},
        {name:'PM2.5',type:'line',smooth:true,data:pm25D,lineStyle:{color:'#ef4444',width:2},itemStyle:{color:'#ef4444'},symbol:'none'}
      ]})
    const no2D=useMonthly?months.map(m=>avg(byMonth[m],'no2')):d.map(r=>r.no2)
    const so2D=useMonthly?months.map(m=>avg(byMonth[m],'so2')):d.map(r=>r.so2)
    const c2=mkChart(chartSub.value)
    c2.setOption({backgroundColor:BG,tooltip:{...TT,trigger:'axis'},legend:{textStyle:{color:TC},top:5},grid:GRID,
      xAxis:{type:'category',data:xData,axisLabel:{color:TC,rotate:30,fontSize:10},axisLine:{lineStyle:{color:GC}}},
      yAxis:{type:'value',name:'浓度μg/m³',nameTextStyle:{color:TC},splitLine:{lineStyle:{color:GC}},axisLabel:{color:TC}},
      series:[
        {name:'NO₂',type:'bar',data:no2D,stack:'poll',itemStyle:{color:'#8b5cf6'},barMaxWidth:15},
        {name:'SO₂',type:'bar',data:so2D,stack:'poll',itemStyle:{color:'#ec4899'},barMaxWidth:15}
      ]})
  }
}

const doQuery=async()=>{
  loading.value=true;page.value=1
  try{
    const ep=form.value.type==='weather'?'/api/data/query/weather':'/api/data/query/air'
    const res=await axios.get(ep,{params:{city:form.value.city,start:form.value.start,end:form.value.end}})
    if(res.data.status==='success'){
      result.value=res.data.data
      await nextTick()
      setTimeout(drawCharts,200)
    } else {
      alert('查询失败: '+res.data.message)
    }
  }catch(e){console.error(e);alert('请求错误: '+e.message)}
  loading.value=false
}

const exportCSV=()=>{
  if(!result.value.length) return
  const cols=tableCols.value
  const csv=[cols.map(c=>c.label).join(','),...result.value.map(r=>cols.map(c=>`"${r[c.key]??''}"`).join(','))].join('\n')
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8;'}))
  a.download=`${form.value.city}_${form.value.type}_${form.value.start}_${form.value.end}.csv`
  a.click()
}

onMounted(async()=>{
  try{const res=await axios.get('/api/data/cities');if(res.data.status==='success')cities.value=res.data.data}catch(e){}
  // 读取路由参数（从首页或地图页跳转过来）
  if(route.query.city) form.value.city=route.query.city
  if(route.query.type) form.value.type=route.query.type
  if(route.query.start) form.value.start=route.query.start
  if(route.query.end) form.value.end=route.query.end
  if(route.query.city) doQuery()
})
onUnmounted(()=>instances.forEach(c=>c.dispose()))
</script>

<style scoped>
*{margin:0;padding:0;box-sizing:border-box}
.page{min-height:100vh;background:#020917;color:#e2e8f0;font-family:'Segoe UI',system-ui,sans-serif}
.nav{display:flex;align-items:center;justify-content:space-between;padding:1rem 1.5rem;background:rgba(15,23,42,0.95);border-bottom:1px solid rgba(6,182,212,0.2);position:sticky;top:0;z-index:10}
.back{color:#06b6d4;text-decoration:none;font-weight:600;font-size:.9rem}
.back:hover{color:#a5f3fc}
.nav h2{font-size:1.1rem;font-weight:700}
.query-layout{display:flex;height:calc(100vh - 57px)}
.query-panel{width:240px;flex-shrink:0;padding:1rem;border-right:1px solid rgba(6,182,212,0.15);overflow-y:auto;background:rgba(15,23,42,0.6);display:flex;flex-direction:column;gap:.75rem}
.panel-title{font-size:.75rem;font-weight:700;color:#64748b;text-transform:uppercase;letter-spacing:.08em}
.form-row{display:flex;flex-direction:column;gap:.3rem}
.form-row label{font-size:.72rem;color:#64748b}
.sel,.inp{padding:.42rem .7rem;background:rgba(2,9,23,0.8);border:1px solid rgba(6,182,212,0.25);border-radius:.4rem;color:#e2e8f0;font-size:.82rem;outline:none;width:100%;cursor:pointer}
.sel:focus,.inp:focus{border-color:rgba(6,182,212,0.6)}
.type-btns{display:flex;gap:.4rem}
.type-btns button{flex:1;padding:.4rem;background:rgba(6,182,212,0.06);border:1px solid rgba(6,182,212,0.15);border-radius:.4rem;color:#94a3b8;font-size:.78rem;cursor:pointer;transition:all .2s}
.type-btns button.active{background:rgba(6,182,212,0.2);border-color:rgba(6,182,212,0.5);color:#06b6d4;font-weight:700}
.quick-ranges{display:flex;flex-wrap:wrap;gap:.3rem;align-items:center}
.qr-lbl{font-size:.7rem;color:#64748b;width:100%}
.qr-btn{padding:.25rem .45rem;background:rgba(139,92,246,0.08);border:1px solid rgba(139,92,246,0.2);border-radius:.3rem;color:#a78bfa;font-size:.72rem;cursor:pointer;transition:all .2s}
.qr-btn:hover{background:rgba(139,92,246,0.2);color:#c4b5fd}
.search-btn{width:100%;padding:.6rem;background:linear-gradient(135deg,#0284c7,#7c3aed);border:none;border-radius:.5rem;color:#fff;font-weight:700;font-size:.88rem;cursor:pointer;transition:all .2s;margin-top:.25rem}
.search-btn:hover:not(:disabled){opacity:.85;transform:translateY(-1px)}
.search-btn:disabled{opacity:.5;cursor:not-allowed}
.result-summary{display:grid;grid-template-columns:1fr 1fr;gap:.4rem;padding-top:.5rem;border-top:1px solid rgba(6,182,212,0.1)}
.rs-item{text-align:center;padding:.4rem;background:rgba(6,182,212,0.04);border-radius:.4rem}
.rs-val{font-size:.95rem;font-weight:700;margin-bottom:.15rem}
.rs-lbl{font-size:.62rem;color:#64748b}
.result-area{flex:1;overflow-y:auto;padding:1rem;display:flex;flex-direction:column;gap:1rem}
.empty-state{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;color:#475569;gap:1rem}
.es-icon{font-size:3rem}
.charts-row{display:grid;grid-template-columns:1fr 1fr;gap:1rem}
.chart-card{background:rgba(15,23,42,0.8);border:1px solid rgba(6,182,212,0.12);border-radius:.75rem;padding:1rem}
.card-title{font-size:.82rem;font-weight:600;color:#94a3b8;margin-bottom:.6rem}
.chart-box{height:220px;width:100%}
.table-wrap{background:rgba(15,23,42,0.8);border:1px solid rgba(6,182,212,0.12);border-radius:.75rem;overflow:hidden}
.table-hd{display:flex;justify-content:space-between;align-items:center;padding:.75rem 1rem;border-bottom:1px solid rgba(6,182,212,0.1);font-size:.82rem;font-weight:600;color:#94a3b8}
.export-btn{padding:.3rem .7rem;background:rgba(16,185,129,0.1);border:1px solid rgba(16,185,129,0.3);border-radius:.35rem;color:#10b981;font-size:.75rem;cursor:pointer;transition:all .2s}
.export-btn:hover{background:rgba(16,185,129,0.2)}
.table-scroll{overflow-x:auto;max-height:300px;overflow-y:auto}
.table-scroll::-webkit-scrollbar{height:4px;width:4px}
.table-scroll::-webkit-scrollbar-thumb{background:rgba(6,182,212,0.3);border-radius:2px}
table{width:100%;border-collapse:collapse;font-size:.78rem}
thead tr{background:rgba(6,182,212,0.08);position:sticky;top:0}
th{padding:.5rem .75rem;text-align:left;color:#64748b;font-weight:600;white-space:nowrap;border-bottom:1px solid rgba(6,182,212,0.1)}
.data-row td{padding:.45rem .75rem;border-bottom:1px solid rgba(15,23,42,0.8);transition:background .15s;white-space:nowrap}
.data-row:hover td{background:rgba(6,182,212,0.06)}
.tg{background:rgba(16,185,129,0.15);color:#10b981;padding:.15rem .4rem;border-radius:.25rem;font-size:.72rem}
.tm{background:rgba(6,182,212,0.15);color:#06b6d4;padding:.15rem .4rem;border-radius:.25rem;font-size:.72rem}
.tl{background:rgba(245,158,11,0.15);color:#f59e0b;padding:.15rem .4rem;border-radius:.25rem;font-size:.72rem}
.th{background:rgba(249,115,22,0.15);color:#f97316;padding:.15rem .4rem;border-radius:.25rem;font-size:.72rem}
.ts{background:rgba(239,68,68,0.15);color:#ef4444;padding:.15rem .4rem;border-radius:.25rem;font-size:.72rem}
.pg{display:flex;align-items:center;justify-content:center;gap:1rem;padding:.6rem;font-size:.82rem;color:#64748b}
.pg button{padding:.3rem .7rem;background:rgba(6,182,212,0.08);border:1px solid rgba(6,182,212,0.2);border-radius:.35rem;color:#06b6d4;cursor:pointer;font-size:.9rem;transition:all .2s}
.pg button:disabled{opacity:.3;cursor:not-allowed}
.pg button:not(:disabled):hover{background:rgba(6,182,212,0.2)}
@media(max-width:768px){.query-layout{flex-direction:column}.query-panel{width:100%;height:auto}.charts-row{grid-template-columns:1fr}}
</style>
