<template>
  <div class="page">
    <nav class="nav">
      <router-link to="/dashboard" class="back">← 返回大屏</router-link>
      <h2>📊 行业指数分析</h2>
      <div class="nav-right">
        <select v-model="city" @change="loadAll" class="sel">
          <option v-for="c in cities" :key="c" :value="c">{{ c }}</option>
        </select>
      </div>
    </nav>
    <div class="charts-grid">
      <div class="chart-card span2">
        <div class="card-title">📈 三大行业指数月度趋势</div>
        <div ref="chartTrend" class="chart-box h300"></div>
      </div>
      <div class="chart-card">
        <div class="card-title">🌾 农业指数分布（区间统计）</div>
        <div ref="chartAgri" class="chart-box"></div>
      </div>
      <div class="chart-card">
        <div class="card-title">✈️ 航空指数分布（区间统计）</div>
        <div ref="chartAviation" class="chart-box"></div>
      </div>
      <div class="chart-card span2">
        <div class="card-title">🕸️ 城市行业指数综合雷达图</div>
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
const chartAgri = ref(null)
const chartAviation = ref(null)
const chartRadar = ref(null)
let instances = []

const BG='#0f172a', TC='#94a3b8', GC='rgba(148,163,184,0.08)'
const COLORS=['#10b981','#06b6d4','#ef4444','#f59e0b','#8b5cf6','#ec4899']
const TT={ backgroundColor:'rgba(15,23,42,0.95)', borderColor:'rgba(6,182,212,0.3)', textStyle:{ color:'#e2e8f0' } }
const GRID={ left:'3%', right:'4%', bottom:'10%', top:'15%', containLabel:true }

const init=(el)=>{ const c=echarts.init(el); instances.push(c); return c }
const xAx=(data)=>({ type:'category', data, axisLabel:{ color:TC, rotate:30, fontSize:11 }, axisLine:{ lineStyle:{ color:GC } }, splitLine:{ show:false } })
const yAx=(name)=>({ type:'value', name, nameTextStyle:{ color:TC }, splitLine:{ lineStyle:{ color:GC } }, axisLabel:{ color:TC } })

const loadAll=()=>{ instances.forEach(c=>c.dispose()); instances=[]; loadTrend(); loadAgri(); loadAviation(); loadRadar() }

const loadTrend=async()=>{
  try{
    const res=await axios.get(`/api/data/industry/trend?city=${city.value}`)
    if(res.data.status!=='success') return
    const d=res.data.data
    const c=init(chartTrend.value)
    c.setOption({
      backgroundColor:BG,
      tooltip:{ ...TT, trigger:'axis' },
      legend:{ textStyle:{ color:TC }, top:5 },
      grid:GRID,
      xAxis:xAx(d.map(r=>r.month)),
      yAxis:{ ...yAx('指数(0-100)'), min:0, max:100 },
      series:[
        { name:'农业指数', type:'line', smooth:true, data:d.map(r=>r.agriculture), lineStyle:{ color:'#10b981',width:2 }, itemStyle:{ color:'#10b981' }, areaStyle:{ color:'rgba(16,185,129,0.08)' } },
        { name:'航空指数', type:'line', smooth:true, data:d.map(r=>r.aviation), lineStyle:{ color:'#06b6d4',width:2 }, itemStyle:{ color:'#06b6d4' }, areaStyle:{ color:'rgba(6,182,212,0.08)' } },
        { name:'灾害风险', type:'line', smooth:true, data:d.map(r=>r.disaster), lineStyle:{ color:'#ef4444',width:2 }, itemStyle:{ color:'#ef4444' }, areaStyle:{ color:'rgba(239,68,68,0.08)' } }
      ]
    })
  }catch(e){}
}

const makeDistChart=(el,data,name,color)=>{
  const bins=[0,20,40,60,80,100]
  const labels=['0-20','20-40','40-60','60-80','80-100']
  const counts=labels.map((_,i)=>data.filter(v=>v>bins[i]&&v<=bins[i+1]).length)
  const c=init(el)
  c.setOption({
    backgroundColor:BG,
    tooltip:{ ...TT, trigger:'axis', axisPointer:{ type:'shadow' } },
    grid:GRID,
    xAxis:xAx(labels),
    yAxis:yAx('天数'),
    series:[{ name, type:'bar', data:counts, barMaxWidth:40,
      itemStyle:{ color:new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color},{offset:1,color:`${color}30`}]) },
      label:{ show:true, position:'top', color:TC, fontSize:11 }
    }]
  })
}

const loadAgri=async()=>{
  try{
    const res=await axios.get(`/api/data/industry/trend?city=${city.value}`)
    if(res.data.status!=='success') return
    const vals=res.data.data.map(r=>Number(r.agriculture))
    makeDistChart(chartAgri.value,vals,'农业指数','#10b981')
  }catch(e){}
}

const loadAviation=async()=>{
  try{
    const res=await axios.get(`/api/data/industry/trend?city=${city.value}`)
    if(res.data.status!=='success') return
    const vals=res.data.data.map(r=>Number(r.aviation))
    makeDistChart(chartAviation.value,vals,'航空指数','#06b6d4')
  }catch(e){}
}

const loadRadar=async()=>{
  try{
    const res=await axios.get('/api/data/industry/radar')
    if(res.data.status!=='success') return
    const d=res.data.data.slice(0,8)
    const c=init(chartRadar.value)
    c.setOption({
      backgroundColor:BG,
      legend:{ textStyle:{ color:TC }, top:5 },
      tooltip:{ ...TT },
      radar:{
        indicator:[
          { name:'农业指数', max:100 },
          { name:'航空指数', max:100 },
          { name:'灾害风险', max:100 }
        ],
        axisName:{ color:TC },
        splitLine:{ lineStyle:{ color:GC } },
        axisLine:{ lineStyle:{ color:GC } },
        center:['50%','55%'], radius:'65%'
      },
      series:[{
        type:'radar',
        data:d.map((r,i)=>({
          name:r.city,
          value:[r.agriculture,r.aviation,r.disaster],
          lineStyle:{ color:COLORS[i%COLORS.length], width:2 },
          areaStyle:{ color:`${COLORS[i%COLORS.length]}25` },
          itemStyle:{ color:COLORS[i%COLORS.length] }
        }))
      }]
    })
  }catch(e){}
}

onMounted(async()=>{
  try{ const res=await axios.get('/api/data/cities'); if(res.data.status==='success') cities.value=res.data.data }catch(e){}
  loadAll()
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
.nav-right{display:flex;align-items:center;gap:.75rem}
.sel{padding:.4rem .8rem;background:var(--form-bg, rgba(30,50,78,0.82));border:1px solid rgba(6,182,212,0.28);border-radius:.4rem;color:#e2e8f0;font-size:.85rem;cursor:pointer;outline:none}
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
