<template>
  <div class="page">
    <nav class="nav">
      <router-link to="/dashboard" class="back">← 返回大屏</router-link>
      <h2>🗺️ 全国城市气象地图</h2>
      <div class="legend">
        <span v-for="l in legend" :key="l.label" class="leg-item">
          <span class="leg-dot" :style="{background:l.color}"></span>{{ l.label }}
        </span>
      </div>
    </nav>
    <div class="map-layout">
      <div class="map-wrap">
        <div ref="mapEl" class="map-el"></div>
      </div>
      <div class="detail-panel">
        <div v-if="!selected" class="detail-empty">
          <div class="de-icon">🗺️</div>
          <p>点击地图上的城市查看详情</p>
          <p class="de-sub">共{{ cityData.length }}个城市有数据</p>
        </div>
        <div v-else class="detail-content">
          <div class="dc-header">
            <span class="dc-city">📍 {{ selected.city }}</span>
            <span class="dc-date">{{ selected.latest?.date }}</span>
          </div>
          <div class="dc-weather">
            <span class="dc-wx-icon">{{ getWxIcon(selected.latest?.day_weather) }}</span>
            <span class="dc-wx-text">{{ selected.latest?.day_weather || '-' }}</span>
          </div>
          <div class="dc-grid">
            <div class="dc-item" v-for="item in detailItems" :key="item.label">
              <span class="dc-icon">{{ item.icon }}</span>
              <div>
                <span class="dc-val" :style="{color:item.color}">{{ item.value }}</span>
                <span class="dc-lbl">{{ item.label }}</span>
              </div>
            </div>
          </div>
          <div class="dc-aqi" v-if="selected.latest?.aqi">
            <div class="aqi-row">
              <span>AQI:</span>
              <span class="aqi-num" :style="{color:aqiColor(selected.latest.aqi)}">{{ selected.latest.aqi }}</span>
              <span class="aqi-lv" :style="{color:aqiColor(selected.latest.aqi)}">{{ selected.latest.air_quality }}</span>
            </div>
            <div class="aqi-bar">
              <div class="aqi-fill" :style="{width:Math.min((selected.latest.aqi/300)*100,100)+'%',background:aqiColor(selected.latest.aqi)}"></div>
            </div>
          </div>
          <div class="dc-stats" v-if="selected.stats">
            <div class="ds-title">📊 历史统计（5年均值）</div>
            <div class="ds-grid">
              <div class="ds-item"><span>均最高温</span><span style="color:#ef4444">{{ selected.stats.avg_max }}°C</span></div>
              <div class="ds-item"><span>均最低温</span><span style="color:#8b5cf6">{{ selected.stats.avg_min }}°C</span></div>
              <div class="ds-item"><span>平均湿度</span><span style="color:#10b981">{{ selected.stats.avg_humidity }}%</span></div>
              <div class="ds-item"><span>年均AQI</span><span style="color:#f59e0b">{{ selected.air_stats?.avg_aqi }}</span></div>
            </div>
          </div>
          <div class="dc-actions">
            <button @click="goQuery('weather')">📈 天气历史</button>
            <button @click="goQuery('air')">💨 空气历史</button>
            <button @click="goWeather">🌤 深度分析</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'
import * as echarts from 'echarts'

const router = useRouter()
const mapEl = ref(null)
const cityData = ref([])
const selected = ref(null)
let mapInstance = null

const CITY_COORDS = {
  '上海':[121.47,31.23],'北京':[116.40,39.90],'广州':[113.26,23.13],
  '深圳':[114.06,22.55],'成都':[104.07,30.67],'武汉':[114.30,30.60],
  '西安':[108.95,34.27],'南京':[118.78,32.07],'杭州':[120.15,30.28],
  '长沙':[112.94,28.23],'郑州':[113.65,34.76],'重庆':[106.55,29.57],
  '沈阳':[123.43,41.80],'哈尔滨':[126.53,45.80],'长春':[125.32,43.82],
  '天津':[117.20,39.12],'石家庄':[114.52,38.05],'太原':[112.55,37.87],
  '合肥':[117.27,31.86],'南昌':[115.89,28.68],'福州':[119.30,26.08],
  '济南':[117.00,36.68],'青岛':[120.33,36.07],'昆明':[102.83,25.05],
  '贵阳':[106.63,26.65],'南宁':[108.37,22.82],'海口':[110.20,20.05],
  '兰州':[103.73,36.03],'西宁':[101.78,36.62],'乌鲁木齐':[87.62,43.82]
}

const legend = [
  {label:'优(0-50)',color:'#10b981'},{label:'良(51-100)',color:'#06b6d4'},
  {label:'轻度(101-150)',color:'#f59e0b'},{label:'中度(151-200)',color:'#f97316'},
  {label:'重度(200+)',color:'#ef4444'}
]

const aqiColor = (aqi) => {
  if(!aqi) return '#94a3b8'
  if(aqi<=50) return '#10b981'
  if(aqi<=100) return '#06b6d4'
  if(aqi<=150) return '#f59e0b'
  if(aqi<=200) return '#f97316'
  return '#ef4444'
}

const getWxIcon = (wx) => {
  if(!wx) return '🌡️'
  if(wx.includes('暴')) return '🌊'
  if(wx.includes('雷')) return '⛈️'
  if(wx.includes('大雨')||wx.includes('中雨')) return '🌧️'
  if(wx.includes('小雨')||wx.includes('雨')) return '🌦️'
  if(wx.includes('雪')) return '❄️'
  if(wx.includes('晴')) return '☀️'
  if(wx.includes('多云')) return '⛅'
  if(wx.includes('阴')) return '☁️'
  if(wx.includes('雾')||wx.includes('霾')) return '🌫️'
  return '🌡️'
}

const detailItems = computed(() => {
  if(!selected.value?.latest) return []
  const l = selected.value.latest
  return [
    {icon:'🌡️',label:'最高温',value:(l.max_temp||'-')+'°C',color:'#ef4444'},
    {icon:'🌡️',label:'最低温',value:(l.min_temp||'-')+'°C',color:'#8b5cf6'},
    {icon:'💧',label:'湿度',value:(l.humidity||'-')+'%',color:'#10b981'},
    {icon:'🌧️',label:'降水',value:(l.precipitation||0)+'mm',color:'#06b6d4'},
    {icon:'🌪️',label:'风向',value:l.wind_direction||'-',color:'#f59e0b'},
    {icon:'💨',label:'PM2.5',value:l.pm25||'-',color:'#ec4899'}
  ]
})

const initMap = (data) => {
  if(!mapEl.value) return
  mapInstance = echarts.init(mapEl.value)
  const scatter = data.map(d => {
    const coord = CITY_COORDS[d.city]
    if(!coord) return null
    return { name:d.city, value:[...coord, d.aqi||50],
      aqi:d.aqi, weather:d.weather, temp:d.temp,
      humidity:d.humidity, max_temp:d.max_temp, min_temp:d.min_temp }
  }).filter(Boolean)

  mapInstance.setOption({
    backgroundColor:'#020917',
    tooltip:{
      trigger:'item',
      backgroundColor:'rgba(15,23,42,0.95)',
      borderColor:'rgba(6,182,212,0.3)',
      textStyle:{color:'#e2e8f0',fontSize:12},
      formatter:(p)=>{
        if(p.seriesType!=='effectScatter') return ''
        const d=p.data
        return `<b style="color:#06b6d4">${d.name}</b><br/>天气:${d.weather||'-'}<br/>温度:${d.temp}°C<br/>AQI:<span style="color:${aqiColor(d.aqi)}">${d.aqi||'-'}</span>`
      }
    },
    geo:{
      map:'china', roam:true, zoom:1.2, center:[104,35],
      label:{show:false},
      itemStyle:{areaColor:'rgba(15,23,42,0.7)',borderColor:'rgba(6,182,212,0.25)',borderWidth:0.8},
      emphasis:{itemStyle:{areaColor:'rgba(6,182,212,0.12)'},label:{show:false}}
    },
    series:[{
      type:'effectScatter', coordinateSystem:'geo', data:scatter,
      symbolSize:(val)=>Math.max(8,Math.min(22,(val[2]||50)/8)),
      itemStyle:{color:(p)=>aqiColor(p.data.aqi)},
      rippleEffect:{brushType:'stroke',scale:3,period:4},
      label:{show:true,formatter:'{b}',position:'right',color:'#94a3b8',fontSize:10},
      emphasis:{label:{color:'#06b6d4',fontWeight:700},itemStyle:{shadowBlur:20,shadowColor:'rgba(6,182,212,0.6)'}}
    }]
  })

  mapInstance.on('click', async(p)=>{
    if(p.seriesType!=='effectScatter') return
    try{
      const res=await axios.get(`/api/data/city/detail?city=${p.data.name}`)
      if(res.data.status==='success') selected.value={city:p.data.name,...res.data.data}
    }catch(e){}
  })

  window.addEventListener('resize', ()=>mapInstance?.resize())
}

const loadMap = async () => {
  try{
    const res=await fetch('https://geo.datav.aliyun.com/areas_v3/bound/100000_full.json')
    const geo=await res.json()
    echarts.registerMap('china',geo)
  }catch(e){
    // 地图数据加载失败时用简单底图
    echarts.registerMap('china',{type:'FeatureCollection',features:[]})
  }
  try{
    const res=await axios.get('/api/data/realtime')
    if(res.data.status==='success'){
      cityData.value=res.data.data
      initMap(res.data.data)
    }
  }catch(e){}
}

const goQuery=(type)=>{
  if(!selected.value) return
  router.push({path:'/query',query:{city:selected.value.city,type}})
}
const goWeather=()=>{
  if(!selected.value) return
  router.push({path:'/weather',query:{city:selected.value.city}})
}

onMounted(()=>loadMap())
onUnmounted(()=>{
  window.removeEventListener('resize',()=>mapInstance?.resize())
  mapInstance?.dispose()
})
</script>

<style scoped>
*{margin:0;padding:0;box-sizing:border-box}
.page{height:100vh;background:#020917;color:#e2e8f0;font-family:'Segoe UI',system-ui,sans-serif;display:flex;flex-direction:column;overflow:hidden}
.nav{display:flex;align-items:center;gap:1rem;padding:.75rem 1.5rem;background:rgba(15,23,42,0.95);border-bottom:1px solid rgba(6,182,212,0.2);flex-shrink:0;flex-wrap:wrap}
.back{color:#06b6d4;text-decoration:none;font-weight:600;font-size:.9rem;white-space:nowrap}
.back:hover{color:#a5f3fc}
.nav h2{font-size:1.1rem;font-weight:700;white-space:nowrap}
.legend{display:flex;gap:.75rem;flex-wrap:wrap;margin-left:auto}
.leg-item{display:flex;align-items:center;gap:.3rem;font-size:.72rem;color:#94a3b8}
.leg-dot{width:.55rem;height:.55rem;border-radius:50%;flex-shrink:0}
.map-layout{flex:1;display:flex;overflow:hidden}
.map-wrap{flex:1;position:relative}
.map-el{width:100%;height:100%}
.detail-panel{width:280px;flex-shrink:0;border-left:1px solid rgba(6,182,212,0.15);background:rgba(15,23,42,0.8);overflow-y:auto;padding:1rem;display:flex;flex-direction:column;gap:1rem}
.detail-empty{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;color:#475569;gap:.75rem;text-align:center}
.de-icon{font-size:2.5rem}
.de-sub{font-size:.75rem;color:#334155}
.detail-content{display:flex;flex-direction:column;gap:.75rem}
.dc-header{display:flex;justify-content:space-between;align-items:center}
.dc-city{font-size:1.1rem;font-weight:700;color:#06b6d4}
.dc-date{font-size:.72rem;color:#64748b}
.dc-weather{display:flex;align-items:center;gap:.5rem;padding:.6rem;background:rgba(6,182,212,0.06);border-radius:.5rem;border:1px solid rgba(6,182,212,0.12)}
.dc-wx-icon{font-size:1.8rem}
.dc-wx-text{font-size:.9rem;font-weight:600}
.dc-grid{display:grid;grid-template-columns:1fr 1fr;gap:.4rem}
.dc-item{display:flex;align-items:center;gap:.4rem;padding:.4rem;background:rgba(15,23,42,0.6);border-radius:.4rem;border:1px solid rgba(255,255,255,0.05)}
.dc-icon{font-size:.9rem}
.dc-val{display:block;font-size:.88rem;font-weight:700}
.dc-lbl{display:block;font-size:.62rem;color:#64748b}
.dc-aqi{padding:.6rem;background:rgba(15,23,42,0.6);border-radius:.5rem;border:1px solid rgba(255,255,255,0.05)}
.aqi-row{display:flex;align-items:center;gap:.5rem;margin-bottom:.4rem;font-size:.85rem}
.aqi-num{font-size:1.2rem;font-weight:700}
.aqi-lv{font-size:.8rem;font-weight:600}
.aqi-bar{height:.4rem;background:rgba(255,255,255,0.08);border-radius:.2rem;overflow:hidden}
.aqi-fill{height:100%;border-radius:.2rem;transition:width .6s ease}
.dc-stats{padding:.6rem;background:rgba(15,23,42,0.6);border-radius:.5rem;border:1px solid rgba(255,255,255,0.05)}
.ds-title{font-size:.75rem;font-weight:600;color:#64748b;margin-bottom:.5rem}
.ds-grid{display:flex;flex-direction:column;gap:.3rem}
.ds-item{display:flex;justify-content:space-between;font-size:.78rem;color:#94a3b8;padding:.2rem 0;border-bottom:1px solid rgba(255,255,255,0.04)}
.dc-actions{display:flex;flex-direction:column;gap:.4rem}
.dc-actions button{padding:.5rem;background:rgba(6,182,212,0.08);border:1px solid rgba(6,182,212,0.2);border-radius:.4rem;color:#06b6d4;font-size:.8rem;cursor:pointer;transition:all .2s;text-align:left}
.dc-actions button:hover{background:rgba(6,182,212,0.2)}
</style>
