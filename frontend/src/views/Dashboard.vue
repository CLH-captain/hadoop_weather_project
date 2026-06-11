<template>
  <div class="screen">
    <canvas ref="canvas" class="particles"></canvas>
    <header class="top-bar">
      <div class="top-left">
        <span class="logo-icon">⛅</span>
        <div>
          <h1 class="sys-title">智能气象分析系统</h1>
          <p class="sys-sub">Intelligent Meteorological Analysis System</p>
        </div>
      </div>
      <div class="top-center">
        <div class="center-time">{{ currentTime }}</div>
        <div class="center-date">{{ currentDate }}</div>
      </div>
      <div class="top-right">
        <div class="sys-stats">
          <div class="sstat" v-for="s in sysStats" :key="s.label">
            <span class="sstat-val">{{ s.value }}</span>
            <span class="sstat-lbl">{{ s.label }}</span>
          </div>
        </div>
        <div class="user-tag">
          <div class="user-dot">{{ userStore.user?.username?.charAt(0).toUpperCase() }}</div>
          <span class="uname">{{ userStore.user?.username }}</span>
          <span v-if="lastUpdate" class="last-update">🕐 {{ lastUpdate }}</span>
          <button @click="fetchData" class="btn-refresh" title="手动刷新实况">⟳</button>
          <button @click="logout" class="btn-exit">退出</button>
        </div>
      </div>
    </header>

    <main class="main-grid">
      <aside class="col-left">
        <div class="panel">
          <div class="panel-hd"><span class="dot c"></span>数据总览</div>
          <div class="ov-grid">
            <div class="ov-item" v-for="o in overview" :key="o.label">
              <div class="ov-val" :style="{color:o.color}">{{ o.value }}</div>
              <div class="ov-lbl">{{ o.label }}</div>
            </div>
          </div>
        </div>
        <div class="panel">
          <div class="panel-hd"><span class="dot g"></span>城市实况</div>
          <div class="city-list">
            <div class="city-row" v-for="c in realtimeWeather" :key="c.city" @click="selectedCity=c" style="cursor:pointer">
              <span class="c-name">{{ c.city }}</span>
              <span class="c-wx">{{ c.weather }}</span>
              <span class="c-temp">{{ c.temp }}°</span>
              <span class="c-aqi" :class="aqiCls(c.aqi)">{{ c.aqi || '-' }}</span>
            </div>
          </div>
        </div>
        <!-- 城市详情弹窗 -->
        <transition name="fade">
          <div v-if="selectedCity" class="city-detail-modal">
            <div class="city-detail-overlay" @click="selectedCity=null"></div>
            <div class="city-detail-card">
              <div class="city-detail-header">
                <span class="city-detail-name">{{ selectedCity.city }}</span>
                <button @click="selectedCity=null" class="city-detail-close">✕</button>
              </div>
              <div class="city-detail-grid">
                <div class="city-detail-item">
                  <span class="city-detail-label">天气</span>
                  <span class="city-detail-value">{{ selectedCity.weather_text || selectedCity.weather || '-' }}</span>
                </div>
                <div class="city-detail-item">
                  <span class="city-detail-label">温度</span>
                  <span class="city-detail-value" :style="{color:tempColor(selectedCity.temp)}">{{ selectedCity.temp || '-' }}°C</span>
                </div>
                <div class="city-detail-item">
                  <span class="city-detail-label">体感</span>
                  <span class="city-detail-value">{{ selectedCity.feels_like || selectedCity.feelsLike || '-' }}°C</span>
                </div>
                <div class="city-detail-item">
                  <span class="city-detail-label">湿度</span>
                  <span class="city-detail-value" style="color:#06b6d4">{{ selectedCity.humidity || '-' }}%</span>
                </div>
                <div class="city-detail-item">
                  <span class="city-detail-label">风向</span>
                  <span class="city-detail-value">{{ selectedCity.wind_dir || selectedCity.windDir || '-' }}</span>
                </div>
                <div class="city-detail-item">
                  <span class="city-detail-label">风速</span>
                  <span class="city-detail-value" style="color:#10b981">{{ selectedCity.wind_speed || selectedCity.windSpeed || '-' }}km/h</span>
                </div>
                <div class="city-detail-item">
                  <span class="city-detail-label">气压</span>
                  <span class="city-detail-value">{{ selectedCity.pressure || '-' }}hPa</span>
                </div>
                <div class="city-detail-item">
                  <span class="city-detail-label">能见度</span>
                  <span class="city-detail-value">{{ selectedCity.vis || selectedCity.visibility || '-' }}km</span>
                </div>
              </div>
              <div class="city-detail-actions">
                <button @click="$router.push({path:'/query',query:{city:selectedCity.city,type:'weather'}})">📈 天气历史</button>
                <button @click="$router.push({path:'/query',query:{city:selectedCity.city,type:'air'}})">💨 空气历史</button>
              </div>
            </div>
          </div>
        </transition>
        <div class="panel">
          <div class="panel-hd"><span class="dot y"></span>系统状态</div>
          <div class="st-list">
            <div class="st-row" v-for="s in sysStatus" :key="s.name">
              <span class="st-dot" :class="s.ok?'on':'off'"></span>
              <span>{{ s.name }}</span>
              <span :class="s.ok?'ok':'ng'">{{ s.ok?'正常':'离线' }}</span>
            </div>
          </div>
        </div>
        <div class="panel rank-panel">
          <div class="panel-hd panel-hd-split">
            <span><span class="dot p"></span>历史月度城市排名</span>
            <router-link to="/city-rank" class="rank-link">全页查看</router-link>
          </div>
          <div class="rank-toolbar">
            <select v-model="rankMonth" @change="fetchCustomRank" class="rank-month">
              <option v-for="m in availableMonths" :key="m" :value="m">{{ m }}</option>
            </select>
            <select v-model="rankMetric" @change="fetchCustomRank" class="rank-metric">
              <option v-for="m in rankMetrics" :key="m.value" :value="m.value">{{ m.label }}</option>
            </select>
          </div>
          <div class="rank-meta">
            <span>{{ rankMeta.month || rankMonth }}</span>
            <span>{{ rankMeta.metricLabel }}</span>
          </div>
          <div v-if="rankLoading" class="rank-empty">正在加载排名...</div>
          <div v-else-if="!customRank.length" class="rank-empty">该月份暂无排名数据</div>
          <div v-else class="rank-list">
            <div class="rank-row" v-for="(item, idx) in customRank" :key="`${item.city}-${idx}`">
              <div class="rank-order" :class="{top3: idx < 3}">{{ idx + 1 }}</div>
              <div class="rank-main">
                <div class="rank-topline">
                  <span class="rank-city">{{ item.city }}</span>
                  <span class="rank-value">{{ formatRankValue(item.metric_value) }}{{ rankMeta.unit }}</span>
                </div>
                <div class="rank-bar-wrap">
                  <div class="rank-bar" :style="{ width: `${rankBarWidth(item.metric_value)}%`, background: getRankBarStyle(rankMetric, item.metric_value).bg, boxShadow: `0 0 14px ${getRankBarStyle(rankMetric, item.metric_value).shadow}` }"></div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </aside>

      <section class="col-center">
        <div class="center-inner">
          <!-- 左侧功能按键 -->
          <div class="side-nav">
            <router-link v-for="m in modules.slice(0,4)" :key="m.name" :to="m.path" class="side-card" :style="{'--cc':m.color}">
              <div class="sc-glow"></div>
              <div class="sc-icon">{{ m.icon }}</div>
              <div class="sc-name">{{ m.name }}</div>
              <div class="sc-desc">{{ m.desc }}</div>
              <div class="sc-count">{{ m.count }}</div>
            </router-link>
          </div>

          <!-- 中间大地图 -->
          <div class="map-panel">
            <div class="panel-hd">
              <span class="dot c"></span>全国实时热力地图
              <span class="map-hint">点击城市查看详情</span>
              <router-link to="/realtime" class="map-link" style="color:#10b981">🔴 实时大屏</router-link>
            </div>
            <!-- 图层切换按钮 -->
            <div class="map-layers">
              <button v-for="l in mapLayers" :key="l.key" 
                :class="{active:activeMapLayer===l.key}"
                @click="switchMapLayer(l.key)"
                :style="activeMapLayer===l.key?{borderColor:l.color,color:l.color,background:'rgba(0,0,0,0.4)'}:{}"
              >{{ l.label }}</button>
            </div>
            <div ref="inlineMapEl" class="inline-map"></div>
            <!-- 图例 -->
            <div class="map-legend">
              <div class="legend-title">{{ activeMapLayerInfo.label }}</div>
              <div class="legend-bar">
                <span>{{ activeMapLayerInfo.min }}</span>
                <div class="legend-gradient" :style="{background:activeMapLayerInfo.gradient}"></div>
                <span>{{ activeMapLayerInfo.max }}</span>
              </div>
            </div>
            <div v-if="mapCity" class="map-popup">
              <div class="mp-header">
                <span class="mp-city">📍 {{ mapCity.cityData?.city || mapCity.name }}</span>
                <button @click="mapCity=null" class="mp-close">✕</button>
              </div>
              <div class="mp-body">
                <span>天气：{{ mapCity.cityData?.weather_text || mapCity.weather || '-' }}</span>
                <span>温度：{{ mapCity.cityData?.temp || mapCity.temp }}°C</span>
                <span>湿度：{{ mapCity.cityData?.humidity || mapCity.humidity }}%</span>
                <span>风速：{{ mapCity.cityData?.wind_speed || mapCity.wind_speed }}km/h</span>
              </div>
              <div class="mp-actions">
                <button @click="goMapQuery('weather')">📈 天气历史</button>
                <button @click="goMapQuery('air')">💨 空气历史</button>
              </div>
            </div>
          </div>

          <!-- 右侧功能按键 -->
          <div class="side-nav">
            <router-link v-for="m in modules.slice(4,9)" :key="m.name" :to="m.path" class="side-card" :style="{'--cc':m.color}">
              <div class="sc-glow"></div>
              <div class="sc-icon">{{ m.icon }}</div>
              <div class="sc-name">{{ m.name }}</div>
              <div class="sc-desc">{{ m.desc }}</div>
              <div class="sc-count">{{ m.count }}</div>
            </router-link>
          </div>
        </div>
      </section>

      <aside class="col-right">
        <!-- 快速历史查询 -->
        <div class="panel qh-panel">
          <div class="panel-hd"><span class="dot c"></span>快速历史查询</div>
          <select v-model="qhCity" class="qh-sel">
            <option v-for="c in qhCities" :key="c" :value="c">{{ c }}</option>
          </select>
          <div class="qh-type-row">
            <button :class="{active:qhType==='weather'}" @click="qhType='weather'">🌤 天气</button>
            <button :class="{active:qhType==='air'}" @click="qhType='air'">💨 空气</button>
          </div>
          <div class="qh-date-row">
            <select v-model="qhStartMonth" @change="syncQhDates" class="qh-sel-month">
              <option v-for="m in availableMonths" :key="'s'+m" :value="m">起 {{ m }}</option>
            </select>
            <span class="qh-to">至</span>
            <select v-model="qhEndMonth" @change="syncQhDates" class="qh-sel-month">
              <option v-for="m in availableMonths" :key="'e'+m" :value="m">止 {{ m }}</option>
            </select>
          </div>
          <div class="qh-date-row qh-date-fine">
            <input type="date" v-model="qhStart" class="qh-inp" :min="dateBounds.min" :max="dateBounds.max">
            <span class="qh-to">至</span>
            <input type="date" v-model="qhEnd" class="qh-inp" :min="dateBounds.min" :max="dateBounds.max">
          </div>
          <div class="qh-ranges">
            <button v-for="r in qhRanges" :key="r.label" @click="setQhRange(r)" class="qhr-btn">{{ r.label }}</button>
          </div>
          <button @click="goQhQuery" class="qh-go">🔍 前往查询</button>
        </div>
        <!-- 7天预报面板 -->
        <div class="panel">
          <div class="panel-hd">
            <span class="dot p"></span>7天天气预报
          </div>
          <div class="fc-panel-city-row">
            <select v-model="fcCity" @change="loadForecastPanel" class="fc-city-sel">
              <option v-for="c in fcCities" :key="c" :value="c">{{ c }}</option>
            </select>
            <router-link to="/prediction" class="fc-full-link">完整 →</router-link>
          </div>
          <div v-if="fcLoading" class="fc-loading">加载中...</div>
          <div v-else-if="!fcDays.length" class="fc-empty">暂无数据</div>
          <div v-else class="fc-list">
            <div v-for="(d, idx) in fcDays" :key="idx" class="fc-row" :class="{ 'fc-today': idx === 0 }">
              <span class="fc-idx">{{ idx === 0 ? '今' : idx === 1 ? '明' : '+' + idx }}</span>
              <span class="fc-icon-sm">{{ fcIcon(d.avg) }}</span>
              <span class="fc-label-sm">{{ fcLabel(d.avg) }}</span>
              <div class="fc-bar-sm">
                <div class="fc-bar-fill-sm" :style="fcBarStyle(d)"></div>
              </div>
              <span class="fc-max">{{ d.max }}°</span>
              <span class="fc-min">{{ d.min }}°</span>
            </div>
          </div>
        </div>
        <!-- 预警提醒面板 -->
        <div class="panel">
          <div class="panel-hd"><span class="dot r pulse"></span>预警提醒</div>
          <div class="warn-list">
            <div v-for="w in warnings" :key="w.id" class="warn-row" :class="w.lv">
              <span class="warn-lv">{{ w.lvt }}</span>
              <div class="warn-body">
                <div class="warn-city">
                  <span>📍 {{ w.city }}</span>
                  <span class="warn-type">{{ w.type }}</span>
                </div>
                <span class="warn-msg">{{ w.msg }}</span>
                <span class="warn-detail">{{ w.detail }}</span>
              </div>
              <span class="warn-dt">{{ w.date }}</span>
            </div>
            <div v-if="!warnings.length" class="no-warn">✅ 当前无预警</div>
          </div>
        </div>
        <div class="panel">
          <div class="panel-hd"><span class="dot c"></span>天气分布</div>
          <div class="qs-list">
            <div class="qs-row" v-for="q in quickStats" :key="q.label">
              <span class="qs-icon">{{ q.icon }}</span>
              <span class="qs-lbl">{{ q.label }}</span>
              <div class="qs-bar-wrap"><div class="qs-bar" :style="{width:q.pct+'%',background:q.color}"></div></div>
              <span class="qs-val">{{ q.value }}</span>
            </div>
          </div>
        </div>
      </aside>
    </main>

    <!-- 预警弹幕 -->
    <div v-if="warnings.length > 0" class="warning-ticker">
      <div class="warning-ticker-content">
        <div v-for="(w, i) in warnings" :key="i" class="warning-ticker-item" :class="w.lv">
          <span class="warning-ticker-icon">⚠️</span>
          <span class="warning-ticker-text">
            <strong>【{{ w.lvt }}预警】</strong> {{ w.city }} {{ w.type }} | {{ w.msg }} | {{ w.date }}
          </span>
        </div>
      </div>
    </div>

    <footer class="bottom-bar">
      <div class="ticker-wrap">
        <div class="ticker">
          <span v-for="t in tickerItems" :key="t">{{ t }}&nbsp;&nbsp;｜&nbsp;&nbsp;</span>
        </div>
      </div>
    </footer>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../stores/user'
import axios from 'axios'
import * as echarts from 'echarts'

const router = useRouter()
const userStore = useUserStore()
const canvas = ref(null)
const inlineMapEl = ref(null)
const mapCity = ref(null)
const lastUpdate = ref('')
let inlineMapInstance = null
let refreshTimer = null
let resizeObserver = null
let resizeListener = null
const currentTime = ref('')
const currentDate = ref('')
const realtimeWeather = ref([])
const realtimeAllCities = ref([])
const selectedCity = ref(null)
const warnings = ref([])

const overview = ref([
  { label: '气象记录', value: '加载中...', color: '#06b6d4' },
  { label: '空气记录', value: '加载中...', color: '#10b981' },
  { label: '覆盖城市', value: '...', color: '#f59e0b' },
  { label: '数据跨度', value: '...', color: '#8b5cf6' }
])
const sysStats = ref([
  { label: '覆盖城市', value: '...' },
  { label: '数据总量', value: '...' },
  { label: '分析样本', value: '...' }
])
const sysStatus = ref([
  { name: '后端服务', ok: true },
  { name: 'MySQL数据库', ok: true },
  { name: 'Ollama AI', ok: false }
])
const quickStats = ref([
  { icon: '☀️', label: '晴/多云', pct: 0, value: '-', color: '#f59e0b' },
  { icon: '🌧️', label: '雨天', pct: 0, value: '-', color: '#06b6d4' },
  { icon: '🌫️', label: '阴天', pct: 0, value: '-', color: '#94a3b8' },
  { icon: '❄️', label: '雪/雾', pct: 0, value: '-', color: '#a5f3fc' }
])
const modules = [
  { name: '大数据分析', path: '/bigdata', icon: '📡', desc: 'Hive+Spark 分析结果可视化', count: '9张图表', color: '#f59e0b' },
  { name: '天气分析', path: '/weather', icon: '🌤️', desc: '温度·降水·湿度·风向分析', count: '6张图表', color: '#06b6d4' },
  { name: '空气质量', path: '/air-quality', icon: '💨', desc: 'AQI·PM2.5·PM10·污染物', count: '5张图表', color: '#10b981' },
  { name: '行业指数', path: '/industry', icon: '📊', desc: '农业·航空·灾害风险指数', count: '4张图表', color: '#f59e0b' },
  { name: '天气预报', path: '/prediction', icon: '🤖', desc: '7天预报·温度走势分析', count: '3张图表', color: '#8b5cf6' },
  { name: '预警中心', path: '/warnings', icon: '⚠️', desc: 'Spark极端事件·历史预警', count: '实时', color: '#ef4444' },
  { name: 'AI智能问答', path: '/ai-chat', icon: '💬', desc: 'Ollama驱动·气象智能分析', count: '在线', color: '#ec4899' },
  { name: '历史数据查询', path: '/query', icon: '🔍', desc: '任意城市·任意时间段查询', count: '5年数据', color: '#06b6d4' },
  { name: '全国气象地图', path: '/map', icon: '🗺️', desc: '点击城市查看实况与历史', count: '30城市', color: '#10b981' }
]

// 热力地图配置
const activeMapLayer = ref('temp')
const mapLayers = [
  {key:'temp',label:'实时温度',color:'#f97316',gradient:'linear-gradient(90deg,#1e3a8a,#3b82f6,#06b6d4,#10b981,#f59e0b,#ef4444)',min:'-10°C',max:'40°C'},
  {key:'humidity',label:'相对湿度',color:'#06b6d4',gradient:'linear-gradient(90deg,#fef3c7,#34d399,#06b6d4,#1e3a5f)',min:'0%',max:'100%'},
  {key:'wind',label:'风速',color:'#10b981',gradient:'linear-gradient(90deg,#d1fae5,#10b981,#065f46)',min:'0',max:'60km/h'},
  {key:'pressure',label:'气压',color:'#8b5cf6',gradient:'linear-gradient(90deg,#ede9fe,#8b5cf6,#2e1065)',min:'980hPa',max:'1025hPa'},
]
const activeMapLayerInfo = computed(() => mapLayers.find(l => l.key===activeMapLayer.value))

const tempColor = t => t>=35?'#ef4444':t>=28?'#f97316':t>=20?'#f59e0b':t>=10?'#10b981':t>=0?'#06b6d4':'#3b82f6'

const switchMapLayer = (key) => {
  activeMapLayer.value = key
  if(inlineMapInstance && inlineMapInstance.updateHeatMap) {
    inlineMapInstance.updateHeatMap()
  }
}

const tickerItems = ref([
  '📡 系统运行正常，数据实时更新中',
  '🌡️ 覆盖全国30个主要城市气象数据',
  '📊 5年历史数据（2021-2026）深度分析',
  '🗺️ 全国气象地图上线，点击城市查看实况',
  '🔍 历史查询功能：任意城市·任意时段',
  '🤖 AI气象分析引擎已就绪',
  '⚡ 18+张专业可视化图表',
  '🌍 智能气象分析系统 v2.0'
])

const aqiCls = (aqi) => {
  if (!aqi) return 'aqi-na'
  if (aqi <= 50) return 'aqi-good'
  if (aqi <= 100) return 'aqi-mod'
  if (aqi <= 150) return 'aqi-sens'
  return 'aqi-bad'
}

const updateTime = () => {
  const now = new Date()
  currentTime.value = now.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
  currentDate.value = now.toLocaleDateString('zh-CN', { year: 'numeric', month: 'long', day: 'numeric', weekday: 'long' })
}

const formatWan = (n) => {
  const num = Number(n) || 0
  if (num >= 10000) return Math.round(num / 10000) + '万+'
  return num.toLocaleString()
}

const fetchData = async () => {
  try {
    const [rtRes, warnRes, ovRes, typeRes] = await Promise.all([
      axios.get('/api/realtime/now'),
      axios.get('/api/data/warnings'),
      axios.get('/api/data/overview'),
      axios.get('/api/data/weather/type-summary').catch(() => ({ data: { status: 'error' } }))
    ])
    if (rtRes.data.status === 'success') {
      const rt = rtRes.data.data
      realtimeWeather.value = rt.slice(0, 8).map(d => ({
        city: d.city,
        weather: d.weather_text,
        temp: d.temp,
        humidity: d.humidity,
        aqi: null  // 实时AQI暂用历史均值
      }))
      lastUpdate.value = rtRes.data.server_time
    }
    if (warnRes.data.status === 'success') {
      // 预警类型和等级的映射
      const warningLevels = [
        { level: 'lv-blue', name: '蓝色', color: '#06b6d4' },
        { level: 'lv-yellow', name: '黄色', color: '#f59e0b' },
        { level: 'lv-orange', name: '橙色', color: '#f97316' },
        { level: 'lv-red', name: '红色', color: '#ef4444' }
      ]
      
      warnings.value = warnRes.data.data.slice(0, 8).map((w, i) => {
        // 根据天气类型和强度分配预警等级
        let level = warningLevels[0]
        let type = '其他'
        
        if (w.day_weather) {
          if (w.day_weather.includes('暴雨')) { level = warningLevels[3]; type = '暴雨' }
          else if (w.day_weather.includes('暴雪')) { level = warningLevels[3]; type = '暴雪' }
          else if (w.day_weather.includes('高温')) { level = warningLevels[2]; type = '高温' }
          else if (w.day_weather.includes('大风')) { level = warningLevels[2]; type = '大风' }
          else if (w.day_weather.includes('雷电')) { level = warningLevels[2]; type = '雷电' }
          else if (w.day_weather.includes('冰雹')) { level = warningLevels[2]; type = '冰雹' }
          else if (w.day_weather.includes('寒潮')) { level = warningLevels[2]; type = '寒潮' }
          else if (w.day_weather.includes('雾')) { level = warningLevels[1]; type = '雾霾' }
          else if (w.day_weather.includes('雨')) { level = warningLevels[1]; type = '降雨' }
          else if (w.day_weather.includes('风')) { level = warningLevels[1]; type = '大风' }
        }
        
        return {
          id: i,
          city: w.city,
          type: type,
          msg: `${w.day_weather} 最高${w.max_temp}°C 最低${w.min_temp}°C`,
          detail: `${w.day_weather}天气，气温在${w.min_temp}°C至${w.max_temp}°C之间，请注意防范。`,
          date: (w.date || '').slice(0, 10),
          lv: level.level,
          lvt: level.name,
          color: level.color
        }
      })
    }
    if (ovRes.data.status === 'success') {
      const d = ovRes.data.data
      overview.value[0].value = Number(d.weather_count).toLocaleString()
      overview.value[1].value = Number(d.air_count).toLocaleString()
      overview.value[2].value = d.city_count + '个'
      overview.value[3].value = (d.data_years || 0) + '年'
      overview.value[3].label = '数据跨度'
      sysStats.value[0].value = d.city_count + '城'
      sysStats.value[1].value = d.data_volume_label || '3165万+'
      sysStats.value[2].value = formatWan(d.bigdata_train_features || d.mysql_total || 0)
      if (d.date_to) rankMonth.value = String(d.date_to).slice(0, 7)
      if (d.date_from) dateBounds.value.min = String(d.date_from).slice(0, 10)
      if (d.date_to) dateBounds.value.max = String(d.date_to).slice(0, 10)
    }
    if (typeRes.data.status === 'success' && typeRes.data.data?.length) {
      quickStats.value = typeRes.data.data.map(t => ({
        icon: t.icon, label: t.label, pct: t.pct, value: t.value, color: t.color
      }))
    }
  } catch (e) { console.error(e) }
}

const checkOllama = async () => {
  try {
    const res = await axios.get('/api/ai/status')
    sysStatus.value[2].ok = res.data.ollama_running
  } catch {}
}

const drawMiniChart = async () => {
  try {
    const res = await axios.get('/api/data/air/trend?city=上海')
    if (res.data.status !== 'success') return
    const raw = res.data.data.slice(-12)
    const c = miniChart.value
    if (!c) return
    const ctx = c.getContext('2d')
    const vals = raw.map(d => parseFloat(d.avg_aqi) || 0)
    const mn = Math.min(...vals), mx = Math.max(...vals) || 1
    const w = c.width, h = c.height, pad = 8
    ctx.clearRect(0, 0, w, h)
    const grad = ctx.createLinearGradient(0, 0, 0, h)
    grad.addColorStop(0, 'rgba(139,92,246,0.5)')
    grad.addColorStop(1, 'rgba(139,92,246,0)')
    ctx.beginPath()
    vals.forEach((v, i) => {
      const x = pad + (i / (vals.length - 1)) * (w - 2 * pad)
      const y = h - pad - ((v - mn) / (mx - mn)) * (h - 2 * pad)
      i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)
    })
    ctx.lineTo(w - pad, h); ctx.lineTo(pad, h); ctx.closePath()
    ctx.fillStyle = grad; ctx.fill()
    ctx.beginPath()
    vals.forEach((v, i) => {
      const x = pad + (i / (vals.length - 1)) * (w - 2 * pad)
      const y = h - pad - ((v - mn) / (mx - mn)) * (h - 2 * pad)
      i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)
    })
    ctx.strokeStyle = '#8b5cf6'; ctx.lineWidth = 2; ctx.stroke()
  } catch (e) {}
}

let animFrame
const initParticles = () => {
  const c = canvas.value
  if (!c) return
  const ctx = c.getContext('2d')
  c.width = window.innerWidth; c.height = window.innerHeight
  const pts = Array.from({ length: 60 }, () => ({
    x: Math.random() * c.width, y: Math.random() * c.height,
    r: Math.random() * 1.5 + 0.3,
    dx: (Math.random() - 0.5) * 0.4, dy: (Math.random() - 0.5) * 0.4,
    a: Math.random() * 0.4 + 0.1
  }))
  const draw = () => {
    ctx.clearRect(0, 0, c.width, c.height)
    pts.forEach(p => {
      ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2)
      ctx.fillStyle = `rgba(99,179,237,${p.a})`; ctx.fill()
      p.x += p.dx; p.y += p.dy
      if (p.x < 0 || p.x > c.width) p.dx *= -1
      if (p.y < 0 || p.y > c.height) p.dy *= -1
    })
    animFrame = requestAnimationFrame(draw)
  }
  draw()
}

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

const initInlineMap = async () => {
  try {
    const geoRes = await fetch('/china.json')
    const geoJson = await geoRes.json()
    echarts.registerMap('china', geoJson)
  } catch(e) {
    echarts.registerMap('china', {type:'FeatureCollection',features:[]})
  }
  try {
    const res = await axios.get('/api/realtime/now')
    if(res.data.status !== 'success') return
    const data = res.data.data
    if(!inlineMapEl.value) return
    inlineMapInstance = echarts.init(inlineMapEl.value)
    
    // 热力地图数据处理
    const updateHeatMap = () => {
      const lbl = activeMapLayer.value
      const scatter = data.map(d => {
        const coord = CITY_COORDS[d.city]
        if(!coord) return null
        let val = 0
        if(lbl === 'temp') val = d.temp
        else if(lbl === 'humidity') val = d.humidity
        else if(lbl === 'wind') val = d.wind_speed
        else val = (d.pressure||1000) - 980
        
        let color = '#94a3b8'
        if(lbl === 'temp'){
          const t = d.temp
          color = t>=38?'#7f1d1d':t>=35?'#ef4444':t>=30?'#f97316':t>=25?'#f59e0b':t>=20?'#10b981':t>=10?'#06b6d4':t>=0?'#3b82f6':'#1e3a8a'
        } else if(lbl === 'humidity'){
          const h = d.humidity
          color = h>=90?'#1e3a5f':h>=70?'#06b6d4':h>=50?'#34d399':h>=30?'#fcd34d':'#fef3c7'
        } else if(lbl === 'wind'){
          const w = d.wind_speed
          color = w>=40?'#065f46':w>=25?'#10b981':w>=15?'#34d399':w>=8?'#a7f3d0':'#d1fae5'
        } else {
          const p = d.pressure||1000
          color = p>=1020?'#2e1065':p>=1010?'#8b5cf6':p>=1000?'#c4b5fd':'#ede9fe'
        }
        
        return {name:d.city, value:[...coord, val], itemStyle:{color}, cityData:d}
      }).filter(Boolean)
      
      inlineMapInstance.setOption({
        backgroundColor:'transparent',
        geo:{
          map:'china', roam:false, zoom:1.2, center:[104,35],
          label:{show:false},
          itemStyle:{areaColor:'rgba(6,182,212,0.05)',borderColor:'rgba(6,182,212,0.2)',borderWidth:0.6},
          emphasis:{itemStyle:{areaColor:'rgba(6,182,212,0.1)'},label:{show:false}}
        },
        series:[{
          type:'effectScatter', coordinateSystem:'geo', data:scatter,
          symbolSize:(val)=>Math.max(12,Math.min(28,(val[2]||50)/2)),
          rippleEffect:{brushType:'fill',scale:3,period:3},
          label:{show:true,formatter:'{b}',position:'right',color:'#64748b',fontSize:8},
          emphasis:{label:{color:'#06b6d4',fontWeight:700,fontSize:9}}
        }]
      })
    }
    
    updateHeatMap()
    // 保存实时数据
    realtimeAllCities.value = data
    // 同时更新 realtimeWeather 用于左列城市实况
    realtimeWeather.value = data.slice(0, 10)
    inlineMapInstance.on('click', (p)=> {
      if(p.seriesType !== 'effectScatter') return
      mapCity.value = p.data
    })
    
    // 保存更新函数供图层切换使用
    inlineMapInstance.updateHeatMap = updateHeatMap
    
    resizeObserver = new ResizeObserver(() => { if(inlineMapInstance && !inlineMapInstance.isDisposed()) inlineMapInstance.resize() })
    resizeObserver.observe(inlineMapEl.value)
    resizeListener = ()=>{ if(inlineMapInstance && !inlineMapInstance.isDisposed()) inlineMapInstance.resize() }
    window.addEventListener('resize', resizeListener)
    setTimeout(()=>{ if(inlineMapInstance && !inlineMapInstance.isDisposed()) inlineMapInstance.resize() }, 300)
    setTimeout(()=>{ if(inlineMapInstance && !inlineMapInstance.isDisposed()) inlineMapInstance.resize() }, 800)
  } catch(e) { console.error(e) }
}

const goMapQuery = (type) => {
  if(!mapCity.value) return
  const cityName = mapCity.value.cityData?.city || mapCity.value.name
  router.push({path:'/query', query:{city:cityName, type}})
}

// 快速历史查询
const qhCity = ref('上海')
const qhType = ref('weather')
const qhStart = ref('2024-01-01')
const qhEnd = ref('2024-12-31')
const qhCities = ref([])
const qhRanges = [
  {label:'近1月',days:30},{label:'近3月',days:90},
  {label:'近半年',days:180},{label:'近1年',days:365},{label:'近3年',days:1095}
]
const rankMonth = ref('2026-03')
const availableMonths = ref([])
const dateBounds = ref({ min: '', max: '' })
const qhStartMonth = ref('')
const qhEndMonth = ref('')
const rankMetric = ref('aqi')
const rankLoading = ref(false)
const customRank = ref([])
const fcCity = ref('上海')
const fcCities = ref([])
const fcDays = ref([])
const fcLoading = ref(false)
const rankMetrics = [
  { value: 'aqi', label: '空气质量 · AQI' },
  { value: 'pm25', label: '空气质量 · PM2.5' },
  { value: 'pm10', label: '空气质量 · PM10' },
  { value: 'precipitation', label: '天气 · 降雨量' },
  { value: 'humidity', label: '天气 · 湿度' },
  { value: 'max_temp', label: '天气 · 最高温' }
]

// 根据指标类型和数值返回渐变颜色
function getRankBarStyle(metric, value) {
  const v = Number(value) || 0

  if (metric === 'aqi') {
    if (v <= 50) return { bg: 'linear-gradient(90deg,#10b981,#34d399)', shadow: 'rgba(16,185,129,0.3)' }
    if (v <= 100) return { bg: 'linear-gradient(90deg,#f59e0b,#fbbf24)', shadow: 'rgba(245,158,11,0.3)' }
    if (v <= 150) return { bg: 'linear-gradient(90deg,#f97316,#fb923c)', shadow: 'rgba(249,115,22,0.3)' }
    if (v <= 200) return { bg: 'linear-gradient(90deg,#ef4444,#f87171)', shadow: 'rgba(239,68,68,0.3)' }
    if (v <= 300) return { bg: 'linear-gradient(90deg,#8b5cf6,#a78bfa)', shadow: 'rgba(139,92,246,0.3)' }
    return { bg: 'linear-gradient(90deg,#7f1d1d,#dc2626)', shadow: 'rgba(220,38,38,0.4)' }
  }

  if (metric === 'pm25') {
    if (v <= 35) return { bg: 'linear-gradient(90deg,#10b981,#34d399)', shadow: 'rgba(16,185,129,0.3)' }
    if (v <= 75) return { bg: 'linear-gradient(90deg,#f59e0b,#fbbf24)', shadow: 'rgba(245,158,11,0.3)' }
    if (v <= 115) return { bg: 'linear-gradient(90deg,#f97316,#fb923c)', shadow: 'rgba(249,115,22,0.3)' }
    if (v <= 150) return { bg: 'linear-gradient(90deg,#ef4444,#f87171)', shadow: 'rgba(239,68,68,0.3)' }
    if (v <= 250) return { bg: 'linear-gradient(90deg,#8b5cf6,#a78bfa)', shadow: 'rgba(139,92,246,0.3)' }
    return { bg: 'linear-gradient(90deg,#7f1d1d,#dc2626)', shadow: 'rgba(220,38,38,0.4)' }
  }

  if (metric === 'pm10') {
    if (v <= 50) return { bg: 'linear-gradient(90deg,#10b981,#34d399)', shadow: 'rgba(16,185,129,0.3)' }
    if (v <= 150) return { bg: 'linear-gradient(90deg,#f59e0b,#fbbf24)', shadow: 'rgba(245,158,11,0.3)' }
    if (v <= 250) return { bg: 'linear-gradient(90deg,#f97316,#fb923c)', shadow: 'rgba(249,115,22,0.3)' }
    if (v <= 350) return { bg: 'linear-gradient(90deg,#ef4444,#f87171)', shadow: 'rgba(239,68,68,0.3)' }
    return { bg: 'linear-gradient(90deg,#8b5cf6,#a78bfa)', shadow: 'rgba(139,92,246,0.3)' }
  }

  if (metric === 'precipitation') {
    if (v <= 10) return { bg: 'linear-gradient(90deg,#06b6d4,#22d3ee)', shadow: 'rgba(6,182,212,0.3)' }
    if (v <= 50) return { bg: 'linear-gradient(90deg,#0284c7,#38bdf8)', shadow: 'rgba(2,132,199,0.3)' }
    if (v <= 100) return { bg: 'linear-gradient(90deg,#2563eb,#60a5fa)', shadow: 'rgba(37,99,235,0.3)' }
    return { bg: 'linear-gradient(90deg,#1e3a8a,#3b82f6)', shadow: 'rgba(30,58,138,0.4)' }
  }

  if (metric === 'humidity') {
    if (v < 30) return { bg: 'linear-gradient(90deg,#f59e0b,#fbbf24)', shadow: 'rgba(245,158,11,0.3)' }
    if (v <= 60) return { bg: 'linear-gradient(90deg,#10b981,#34d399)', shadow: 'rgba(16,185,129,0.3)' }
    if (v <= 80) return { bg: 'linear-gradient(90deg,#06b6d4,#22d3ee)', shadow: 'rgba(6,182,212,0.3)' }
    return { bg: 'linear-gradient(90deg,#1e3a8a,#3b82f6)', shadow: 'rgba(30,58,138,0.4)' }
  }

  if (metric === 'max_temp') {
    if (v < 10) return { bg: 'linear-gradient(90deg,#3b82f6,#60a5fa)', shadow: 'rgba(59,130,246,0.3)' }
    if (v < 20) return { bg: 'linear-gradient(90deg,#06b6d4,#22d3ee)', shadow: 'rgba(6,182,212,0.3)' }
    if (v < 28) return { bg: 'linear-gradient(90deg,#10b981,#34d399)', shadow: 'rgba(16,185,129,0.3)' }
    if (v < 33) return { bg: 'linear-gradient(90deg,#f59e0b,#fbbf24)', shadow: 'rgba(245,158,11,0.3)' }
    if (v < 38) return { bg: 'linear-gradient(90deg,#f97316,#fb923c)', shadow: 'rgba(249,115,22,0.3)' }
    return { bg: 'linear-gradient(90deg,#ef4444,#f87171)', shadow: 'rgba(239,68,68,0.3)' }
  }

  return { bg: 'linear-gradient(90deg,#8b5cf6,#a78bfa)', shadow: 'rgba(139,92,246,0.3)' }
}

const rankMeta = ref({ metricLabel: 'AQI月均值', unit: '', month: '2026-03' })
const formatRankValue = (value) => Number(value || 0).toFixed(rankMetric.value === 'aqi' ? 0 : 1)
const rankBarWidth = (value) => {
  if (!customRank.value.length) return 0
  const nums = customRank.value.map(item => Number(item.metric_value || 0))
  const max = Math.max(...nums, 1)
  return Math.max(10, (Number(value || 0) / max) * 100)
}
const fetchCustomRank = async () => {
  rankLoading.value = true
  try {
    const res = await axios.get('/api/data/custom-rank', {
      params: { month: rankMonth.value, metric: rankMetric.value, limit: 8 }
    })
    if (res.data.status === 'success') {
      customRank.value = res.data.data
      rankMeta.value = {
        metricLabel: res.data.metric_label,
        unit: res.data.unit || '',
        month: res.data.month
      }
      if (res.data.month) rankMonth.value = res.data.month
    }
  } catch (e) {
    console.error(e)
    customRank.value = []
  } finally {
    rankLoading.value = false
  }
}
const setQhRange = (r) => {
  const end = dateBounds.value.max ? new Date(dateBounds.value.max) : new Date()
  const start = new Date(end)
  start.setDate(start.getDate() - r.days)
  if (dateBounds.value.min && start < new Date(dateBounds.value.min)) {
    start.setTime(new Date(dateBounds.value.min).getTime())
  }
  qhEnd.value = end.toISOString().slice(0, 10)
  qhStart.value = start.toISOString().slice(0, 10)
  qhStartMonth.value = qhStart.value.slice(0, 7)
  qhEndMonth.value = qhEnd.value.slice(0, 7)
}

const monthLastDay = (ym) => {
  const [y, m] = ym.split('-').map(Number)
  return new Date(y, m, 0).getDate()
}

const syncQhDates = () => {
  if (qhStartMonth.value) qhStart.value = `${qhStartMonth.value}-01`
  if (qhEndMonth.value) {
    const last = monthLastDay(qhEndMonth.value)
    qhEnd.value = `${qhEndMonth.value}-${String(last).padStart(2, '0')}`
  }
}

const loadAvailableMonths = async () => {
  try {
    const res = await axios.get('/api/data/available-months')
    if (res.data.status === 'success' && res.data.data?.length) {
      availableMonths.value = res.data.data
      if (!availableMonths.value.includes(rankMonth.value)) {
        rankMonth.value = availableMonths.value[0]
      }
      qhEndMonth.value = availableMonths.value[0]
      qhStartMonth.value = availableMonths.value[Math.min(11, availableMonths.value.length - 1)] || availableMonths.value[0]
      syncQhDates()
    }
  } catch (e) { console.error(e) }
}

const goQhQuery = () => {
  router.push({path:'/query', query:{city:qhCity.value, type:qhType.value, start:qhStart.value, end:qhEnd.value}})
}

// ===== 7天预报面板 =====
function fcIcon(avg) {
  if (avg >= 30) return '☀️'
  if (avg >= 25) return '🌤️'
  if (avg >= 20) return '⛅'
  if (avg >= 15) return '☁️'
  if (avg >= 8) return '🌥️'
  if (avg >= 2) return '🌧️'
  return '❄️'
}
function fcLabel(avg) {
  if (avg >= 30) return '晴'
  if (avg >= 25) return '晴间多云'
  if (avg >= 20) return '多云'
  if (avg >= 15) return '阴'
  if (avg >= 8) return '小雨'
  if (avg >= 2) return '小雨'
  return '雨夹雪'
}
function fcBarStyle(d) {
  const allMins = fcDays.value.map(x => x.min)
  const allMaxs = fcDays.value.map(x => x.max)
  const gMin = Math.min(...allMins)
  const gMax = Math.max(...allMaxs)
  const range = gMax - gMin || 1
  const top = Math.max(0, ((gMax - d.max) / range) * 100)
  const bot = Math.max(0, ((gMax - d.min) / range) * 100)
  return { top: top + '%', bottom: (100 - bot) + '%' }
}
const loadForecastPanel = async () => {
  fcLoading.value = true
  try {
    const res = await axios.get(`/api/predict/result?city=${fcCity.value}`)
    if (res.data.status !== 'success' || !res.data.data?.length) {
      fcDays.value = []
      return
    }
    const raw = res.data.data
    const WEEKDAYS = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
    fcDays.value = raw.map(r => {
      const d = new Date(r.target_date)
      const max = parseFloat(r.pred_max_temp)
      const min = parseFloat(r.pred_min_temp)
      return {
        date: r.target_date,
        weekday: WEEKDAYS[d.getDay()],
        dateStr: `${d.getMonth() + 1}/${d.getDate()}`,
        max: Math.round(max),
        min: Math.round(min),
        avg: Math.round((max + min) / 2),
      }
    })
  } catch (e) {
    fcDays.value = []
  } finally {
    fcLoading.value = false
  }
}

const logout = () => { userStore.logout(); router.push('/login') }

let timer
onMounted(async () => {
  updateTime()
  timer = setInterval(updateTime, 1000)
  initParticles()
  fetchData()
  checkOllama()
  setTimeout(drawMiniChart, 800)
  await nextTick()
  setTimeout(initInlineMap, 300)
  axios.get('/api/data/cities').then(r => {
    if(r.data.status==='success') {
      qhCities.value = r.data.data
      fcCities.value = r.data.data
      fcCity.value = r.data.data[0] || '上海'
      loadForecastPanel()
    }
  }).catch(()=>{})
  loadAvailableMonths()
  fetchCustomRank()
  // 每60秒自动刷新实况数据
  refreshTimer = setInterval(fetchData, 60000)
})
onUnmounted(() => {
  clearInterval(timer)
  clearInterval(refreshTimer)
  cancelAnimationFrame(animFrame)
  if(resizeObserver) resizeObserver.disconnect()
  if(resizeListener) window.removeEventListener('resize', resizeListener)
  inlineMapInstance?.dispose()
})
</script>

<style scoped>
*{margin:0;padding:0;box-sizing:border-box}
.screen{width:100vw;height:100vh;background:radial-gradient(circle at top,#11243b 0%,#091423 45%,#06101d 100%);color:#e2e8f0;display:flex;flex-direction:column;overflow:hidden;font-family:'Segoe UI',system-ui,sans-serif}
.particles{position:fixed;top:0;left:0;width:100%;height:100%;pointer-events:none;z-index:0}

/* 顶部 */
.top-bar{position:relative;z-index:10;display:flex;align-items:center;justify-content:space-between;padding:0 1.5rem;height:70px;background:linear-gradient(180deg,rgba(9,20,35,0.88),rgba(9,20,35,0.56));border-bottom:1px solid rgba(125,211,252,0.16);box-shadow:0 0 24px rgba(56,189,248,0.08)}
.top-left{display:flex;align-items:center;gap:.75rem}
.logo-icon{font-size:2rem;animation:spin 20s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.sys-title{font-size:1.4rem;font-weight:700;background:linear-gradient(135deg,#06b6d4,#8b5cf6);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;letter-spacing:.05em}
.sys-sub{font-size:.65rem;color:#475569;letter-spacing:.1em}
.top-center{text-align:center}
.center-time{font-size:1.6rem;font-weight:700;color:#06b6d4;font-variant-numeric:tabular-nums;text-shadow:0 0 20px rgba(6,182,212,0.5)}
.center-date{font-size:.7rem;color:#64748b;margin-top:.15rem}
.top-right{display:flex;align-items:center;gap:1.5rem}
.sys-stats{display:flex;gap:1.5rem}
.sstat{display:flex;flex-direction:column;align-items:center;gap:.1rem}
.sstat-val{font-size:1rem;font-weight:700;color:#06b6d4}
.sstat-lbl{font-size:.6rem;color:#64748b}
.user-tag{display:flex;align-items:center;gap:.5rem;padding:.4rem .75rem;background:rgba(6,182,212,0.05);border:1px solid rgba(6,182,212,0.2);border-radius:.5rem}
.user-dot{width:1.8rem;height:1.8rem;border-radius:50%;background:linear-gradient(135deg,#8b5cf6,#06b6d4);display:flex;align-items:center;justify-content:center;font-weight:700;font-size:.8rem}
.uname{font-size:.8rem;color:#94a3b8}
.btn-exit{padding:.3rem .6rem;background:rgba(239,68,68,0.15);border:1px solid rgba(239,68,68,0.3);border-radius:.35rem;color:#f87171;font-size:.75rem;cursor:pointer;transition:all .2s}
.btn-exit:hover{background:rgba(239,68,68,0.3)}
.btn-refresh{padding:.3rem .5rem;background:rgba(6,182,212,0.1);border:1px solid rgba(6,182,212,0.25);border-radius:.35rem;color:#06b6d4;font-size:1rem;cursor:pointer;transition:all .2s;line-height:1}
.btn-refresh:hover{background:rgba(6,182,212,0.25);transform:rotate(180deg)}
.last-update{font-size:.62rem;color:#475569;white-space:nowrap}

/* 主体 */
.main-grid{flex:1;display:grid;grid-template-columns:260px 1fr 280px;gap:0;overflow:hidden;position:relative;z-index:5;min-height:0}
.col-left,.col-right{display:flex;flex-direction:column;gap:.75rem;padding:.75rem;overflow-y:auto;background:rgba(10,22,36,0.34)}
/* 面板 */
.panel{background:linear-gradient(180deg,rgba(19,33,53,0.74),rgba(10,18,31,0.64));border:1px solid rgba(125,211,252,0.12);border-radius:.75rem;padding:.75rem;backdrop-filter:blur(12px);box-shadow:inset 0 1px 0 rgba(255,255,255,0.03)}
.map-panel{display:flex;flex-direction:column;min-height:0;padding:.75rem;background:linear-gradient(180deg,rgba(19,33,53,0.74),rgba(10,18,31,0.64));border:1px solid rgba(125,211,252,0.12);border-radius:.75rem;backdrop-filter:blur(12px);box-shadow:inset 0 1px 0 rgba(255,255,255,0.03)}
.map-panel .panel-hd{flex-shrink:0}
.map-hint{font-size:.65rem;color:#475569;margin-left:.5rem;font-weight:400;text-transform:none;letter-spacing:0}
.map-link{margin-left:auto;font-size:.7rem;color:#06b6d4;text-decoration:none;font-weight:600;text-transform:none;letter-spacing:0}
.map-link:hover{color:#a5f3fc}
.inline-map{flex:1;min-height:320px;width:100%;border-radius:.4rem;overflow:hidden}
.map-layers{display:flex;gap:.4rem;margin-bottom:.6rem;flex-shrink:0}
.map-layers button{padding:.3rem .65rem;background:rgba(15,23,42,0.8);border:1px solid rgba(255,255,255,0.08);border-radius:.4rem;color:#64748b;font-size:.75rem;cursor:pointer;transition:all .25s}
.map-layers button:hover{color:#94a3b8}
.map-layers button.active{font-weight:700}
.map-legend{position:absolute;bottom:.75rem;left:50%;transform:translateX(-50%);background:rgba(2,9,23,0.85);border:1px solid rgba(6,182,212,0.2);border-radius:.5rem;padding:.4rem .75rem;display:flex;align-items:center;gap:.6rem;z-index:5}
.legend-title{font-size:.7rem;color:#94a3b8;white-space:nowrap}
.legend-bar{display:flex;align-items:center;gap:.4rem;font-size:.65rem;color:#64748b}
.legend-gradient{width:100px;height:.4rem;border-radius:.2rem}

/* 城市详情弹窗 */
.city-detail-modal{position:fixed;top:0;left:0;right:0;bottom:0;z-index:100;display:flex;align-items:center;justify-content:center}
.city-detail-overlay{position:absolute;inset:0;background:rgba(0,0,0,0.7);backdrop-filter:blur(4px)}
.city-detail-card{position:relative;z-index:101;width:90%;max-width:350px;background:rgba(2,9,23,0.95);border:1px solid rgba(6,182,212,0.3);border-radius:.8rem;padding:1.2rem;box-shadow:0 20px 60px rgba(0,0,0,0.8)}
.city-detail-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:1rem}
.city-detail-name{font-size:1.1rem;font-weight:700;color:#06b6d4}
.city-detail-close{background:none;border:none;color:#64748b;font-size:1.3rem;cursor:pointer}
.city-detail-grid{display:grid;grid-template-columns:1fr 1fr;gap:.6rem;margin-bottom:1rem}
.city-detail-item{display:flex;flex-direction:column;gap:.2rem;padding:.5rem;background:rgba(15,23,42,0.8);border-radius:.4rem}
.city-detail-label{font-size:.65rem;color:#64748b}
.city-detail-value{font-size:.85rem;font-weight:600;color:#e2e8f0}
.city-detail-actions{display:flex;gap:.5rem}
.city-detail-actions button{flex:1;padding:.4rem;background:rgba(6,182,212,0.1);border:1px solid rgba(6,182,212,0.2);border-radius:.4rem;color:#06b6d4;font-size:.75rem;cursor:pointer;transition:all .2s}
.city-detail-actions button:hover{background:rgba(6,182,212,0.2)}

/* 预警弹幕 */
.warning-ticker{position:fixed;bottom:20px;left:0;right:0;z-index:50;padding:0 2rem}
.warning-ticker-content{display:flex;gap:1.5rem;animation:scroll-left 30s linear infinite;white-space:nowrap}
.warning-ticker-item{display:flex;align-items:center;gap:1rem;padding:.9rem 1.2rem;font-size:.82rem;color:#fff;flex-shrink:0;background:linear-gradient(135deg,rgba(248,113,113,0.11),rgba(239,68,68,0.05));border:1px solid rgba(248,113,113,0.18);border-radius:.8rem;backdrop-filter:blur(12px);box-shadow:0 8px 24px rgba(248,113,113,0.08);transition:all .3s}
.warning-ticker-item:hover{background:linear-gradient(135deg,rgba(239,68,68,0.25),rgba(239,68,68,0.15));border-color:rgba(239,68,68,0.5);box-shadow:0 12px 40px rgba(239,68,68,0.2)}
.warning-ticker-item.lv-orange{background:linear-gradient(135deg,rgba(251,146,60,0.12),rgba(249,115,22,0.05));border-color:rgba(251,146,60,0.2)}
.warning-ticker-item.lv-orange:hover{background:linear-gradient(135deg,rgba(249,115,22,0.25),rgba(249,115,22,0.15));border-color:rgba(249,115,22,0.5)}
.warning-ticker-icon{font-size:1.3rem;font-weight:700;animation:pulse-warn 1.5s ease-in-out infinite}
.warning-ticker-text{font-weight:600;letter-spacing:.5px;line-height:1.4}
@keyframes scroll-left{0%{transform:translateX(100%)};100%{transform:translateX(-100%)}}
@keyframes pulse-warn{0%,100%{opacity:1;transform:scale(1)};50%{opacity:.7;transform:scale(1.1)}}
.fade-enter-active,.fade-leave-active{transition:opacity .3s}.fade-enter-from,.fade-leave-to{opacity:0}
.panel-hd{font-size:.75rem;font-weight:600;color:#94a3b8;margin-bottom:.6rem;display:flex;align-items:center;gap:.4rem;text-transform:uppercase;letter-spacing:.08em}
.dot{width:.45rem;height:.45rem;border-radius:50%;display:inline-block}
.dot.c{background:#06b6d4;box-shadow:0 0 6px #06b6d4}
.dot.g{background:#10b981;box-shadow:0 0 6px #10b981}
.dot.y{background:#f59e0b;box-shadow:0 0 6px #f59e0b}
.dot.r{background:#ef4444;box-shadow:0 0 6px #ef4444}
.dot.p{background:#8b5cf6;box-shadow:0 0 6px #8b5cf6}
.dot.pulse{animation:pulse 1.5s infinite}
@keyframes pulse{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.5;transform:scale(1.3)}}

/* 数据总览 */
.ov-grid{display:grid;grid-template-columns:1fr 1fr;gap:.5rem}
.ov-item{text-align:center;padding:.5rem;background:rgba(6,182,212,0.05);border-radius:.5rem;border:1px solid rgba(6,182,212,0.1)}
.ov-val{font-size:1.1rem;font-weight:700;margin-bottom:.2rem}
.ov-lbl{font-size:.65rem;color:#64748b}

/* 城市列表 */
.city-list{display:flex;flex-direction:column;gap:.3rem}
.city-row{display:flex;align-items:center;gap:.4rem;padding:.35rem .5rem;border-radius:.4rem;transition:background .2s;cursor:default}
.city-row:hover{background:rgba(6,182,212,0.08)}
.c-name{font-size:.8rem;font-weight:600;width:2.5rem;flex-shrink:0}
.c-wx{font-size:.7rem;color:#94a3b8;flex:1}
.c-temp{font-size:.8rem;font-weight:600;color:#06b6d4;width:2.5rem;text-align:right}
.c-aqi{font-size:.65rem;font-weight:700;padding:.1rem .35rem;border-radius:.25rem;margin-left:.25rem}
.aqi-good{background:rgba(16,185,129,0.2);color:#10b981}
.aqi-mod{background:rgba(245,158,11,0.2);color:#f59e0b}
.aqi-sens{background:rgba(239,68,68,0.2);color:#ef4444}
.aqi-bad{background:rgba(139,0,0,0.3);color:#fca5a5}
.aqi-na{background:rgba(100,116,139,0.2);color:#94a3b8}

/* 系统状态 */
.st-list{display:flex;flex-direction:column;gap:.4rem}
.st-row{display:flex;align-items:center;gap:.5rem;font-size:.8rem}
.st-dot{width:.4rem;height:.4rem;border-radius:50%;flex-shrink:0}
.st-dot.on{background:#10b981;box-shadow:0 0 6px #10b981}
.st-dot.off{background:#ef4444}
.ok{margin-left:auto;color:#10b981;font-size:.75rem}
.ng{margin-left:auto;color:#ef4444;font-size:.75rem}

/* 中列 */
.col-center{padding:.75rem;overflow:hidden;display:flex;flex-direction:column}
.center-inner{flex:1;display:grid;grid-template-columns:170px 1fr 170px;gap:.7rem;min-height:0}
.side-nav{display:flex;flex-direction:column;gap:.55rem;min-height:0}
.side-card{
  position:relative;display:flex;flex-direction:column;
  padding:1.1rem 1rem 1rem;
  border-radius:.8rem;
  border:1px solid rgba(255,255,255,0.07);
  background:linear-gradient(145deg,rgba(23,37,58,0.84),rgba(10,18,31,0.78));
  text-decoration:none;color:#e2e8f0;
  overflow:hidden;transition:all .35s cubic-bezier(.4,0,.2,1);
  cursor:pointer;flex:1;
  box-shadow:inset 0 1px 0 rgba(255,255,255,0.05)
}
.side-card::before{
  content:'';position:absolute;top:0;left:0;right:0;height:2px;
  background:linear-gradient(90deg,transparent,var(--cc),transparent);
  opacity:.5;transition:opacity .3s
}
.side-card::after{
  content:'';position:absolute;inset:0;
  background:radial-gradient(ellipse at top left,color-mix(in srgb,var(--cc) 8%,transparent) 0%,transparent 60%);
  opacity:0;transition:opacity .35s
}
.side-card:hover{border-color:color-mix(in srgb,var(--cc) 50%,transparent);transform:translateX(0) scale(1.03);box-shadow:0 8px 30px rgba(0,0,0,0.5),0 0 20px color-mix(in srgb,var(--cc) 18%,transparent),inset 0 1px 0 rgba(255,255,255,0.1)}
.side-card:hover::before{opacity:1}
.side-card:hover::after{opacity:1}
.sc-glow{position:absolute;top:0;left:0;bottom:0;width:3px;background:linear-gradient(180deg,transparent,var(--cc),transparent);opacity:0;transition:opacity .35s}
.side-card:hover .sc-glow{opacity:1}
.sc-icon{font-size:2.2rem;line-height:1;margin-bottom:.5rem;filter:drop-shadow(0 0 8px color-mix(in srgb,var(--cc) 60%,transparent));transition:transform .3s}
.side-card:hover .sc-icon{transform:scale(1.15)}
.sc-name{font-size:.95rem;font-weight:800;color:#f1f5f9;margin-bottom:.3rem;letter-spacing:.02em}
.sc-desc{font-size:.68rem;color:#475569;line-height:1.45;flex:1}
.sc-count{
  font-size:.66rem;padding:.2rem .5rem;
  border-radius:.3rem;
  background:color-mix(in srgb,var(--cc) 12%,transparent);
  color:var(--cc);border:1px solid color-mix(in srgb,var(--cc) 25%,transparent);
  margin-top:.45rem;align-self:flex-start;
  font-weight:700;letter-spacing:.03em
}

/* 预警 */
.warn-list{display:flex;flex-direction:column;gap:.4rem;max-height:150px;overflow-y:auto}
.warn-row{display:flex;align-items:flex-start;gap:.4rem;padding:.4rem;border-radius:.4rem;background:rgba(239,68,68,0.05);border-left:2px solid rgba(239,68,68,0.3)}
.warn-lv{flex-shrink:0;font-size:.6rem;font-weight:700;padding:.15rem .3rem;border-radius:.2rem}
.warn-row{display:flex;align-items:flex-start;gap:.4rem;padding:.6rem;border-radius:.6rem;background:rgba(239,68,68,0.05);border-left:3px solid rgba(239,68,68,0.3);transition:all .3s}
.warn-row.lv-blue{background:rgba(6,182,212,0.05);border-left-color:rgba(6,182,212,0.5)}
.warn-row.lv-yellow{background:rgba(245,158,11,0.05);border-left-color:rgba(245,158,11,0.5)}
.warn-row.lv-orange{background:rgba(249,115,22,0.05);border-left-color:rgba(249,115,22,0.5)}
.warn-row.lv-red{background:rgba(239,68,68,0.08);border-left-color:rgba(239,68,68,0.6)}
.warn-row:hover{transform:translateX(4px);background:rgba(239,68,68,0.1)}
.warn-lv{flex-shrink:0;font-size:.65rem;font-weight:700;padding:.2rem .4rem;border-radius:.3rem;background:rgba(239,68,68,0.2);color:#fca5a5;text-transform:uppercase}
.warn-row.lv-blue .warn-lv{background:rgba(6,182,212,0.2);color:#67e8f9}
.warn-row.lv-yellow .warn-lv{background:rgba(245,158,11,0.2);color:#fcd34d}
.warn-row.lv-orange .warn-lv{background:rgba(249,115,22,0.2);color:#fed7aa}
.warn-row.lv-red .warn-lv{background:rgba(239,68,68,0.3);color:#fca5a5}
.warn-body{flex:1;display:flex;flex-direction:column;gap:.25rem}
.warn-city{font-weight:700;color:#e2e8f0;font-size:.85rem;display:flex;align-items:center;gap:.4rem}
.warn-type{font-size:.7rem;padding:.15rem .35rem;border-radius:.25rem;background:rgba(139,92,246,0.2);color:#d8b4fe;font-weight:600}
.warn-msg{color:#cbd5e1;font-size:.75rem;line-height:1.4}
.warn-detail{color:#94a3b8;font-size:.7rem;line-height:1.3;margin-top:.2rem;padding-top:.2rem;border-top:1px solid rgba(255,255,255,0.05)}
.warn-dt{flex-shrink:0;font-size:.65rem;color:#64748b;white-space:nowrap}
.lv-red{background:rgba(239,68,68,0.3);color:#fca5a5}
.lv-orange{background:rgba(245,158,11,0.3);color:#fcd34d}
.warn-body{flex:1;min-width:0}
.warn-city{font-size:.75rem;font-weight:600;display:block}
.warn-msg{font-size:.65rem;color:#94a3b8;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.warn-dt{font-size:.6rem;color:#475569;flex-shrink:0}
.no-warn{font-size:.8rem;color:#10b981;text-align:center;padding:.5rem}

/* 迷你图 */
.mini-chart{width:100%;display:block;border-radius:.4rem}

/* 快速统计 */
.qs-list{display:flex;flex-direction:column;gap:.5rem}
.qs-row{display:flex;align-items:center;gap:.4rem;font-size:.75rem}
.qs-icon{width:1.2rem;text-align:center}
.qs-lbl{width:3rem;color:#94a3b8}
.qs-bar-wrap{flex:1;height:.35rem;background:rgba(255,255,255,0.05);border-radius:.2rem;overflow:hidden}
.qs-bar{height:100%;border-radius:.2rem;transition:width .8s ease}
.qs-val{width:2.5rem;text-align:right;color:#06b6d4;font-weight:600}

/* 快速查询 */
.qh-panel{display:flex;flex-direction:column;gap:.5rem}
.qh-sel{width:100%;padding:.4rem .6rem;background:rgba(2,9,23,0.8);border:1px solid rgba(6,182,212,0.25);border-radius:.4rem;color:#e2e8f0;font-size:.8rem;outline:none;cursor:pointer}
.qh-type-row{display:flex;gap:.4rem}
.qh-type-row button{flex:1;padding:.35rem;background:rgba(6,182,212,0.06);border:1px solid rgba(6,182,212,0.15);border-radius:.4rem;color:#94a3b8;font-size:.75rem;cursor:pointer;transition:all .2s}
.qh-type-row button.active{background:rgba(6,182,212,0.2);border-color:rgba(6,182,212,0.5);color:#06b6d4;font-weight:700}
.qh-date-row{display:flex;align-items:center;gap:.35rem}
.qh-date-fine{margin-top:.35rem;opacity:.85}
.qh-sel-month{flex:1;padding:.35rem .4rem;background:rgba(2,9,23,0.8);border:1px solid rgba(6,182,212,0.25);border-radius:.35rem;color:#e2e8f0;font-size:.72rem;outline:none;min-width:0;cursor:pointer}
.qh-inp{flex:1;padding:.35rem .4rem;background:rgba(2,9,23,0.8);border:1px solid rgba(6,182,212,0.2);border-radius:.35rem;color:#e2e8f0;font-size:.72rem;outline:none;min-width:0;color-scheme:dark}
.qh-inp::-webkit-calendar-picker-indicator,.rank-month::-webkit-calendar-picker-indicator{filter:invert(0.85);cursor:pointer;opacity:1}
.qh-to{font-size:.72rem;color:#64748b;flex-shrink:0}
.qh-ranges{display:flex;flex-wrap:wrap;gap:.3rem}
.qhr-btn{padding:.2rem .4rem;background:rgba(139,92,246,0.08);border:1px solid rgba(139,92,246,0.2);border-radius:.3rem;color:#a78bfa;font-size:.68rem;cursor:pointer;transition:all .2s}
.qhr-btn:hover{background:rgba(139,92,246,0.2);color:#c4b5fd}
.qh-go{width:100%;padding:.45rem;background:linear-gradient(135deg,#0284c7,#7c3aed);border:none;border-radius:.4rem;color:#fff;font-weight:700;font-size:.82rem;cursor:pointer;transition:all .2s}
.qh-go:hover{opacity:.85;transform:translateY(-1px)}

/* 底部跑马灯 */
.bottom-bar{height:32px;border-top:1px solid rgba(6,182,212,0.15);background:rgba(2,9,23,0.9);overflow:hidden;display:flex;align-items:center;position:relative;z-index:10}

/* 内嵌地图 */
.map-panel .panel-hd{flex-shrink:0}
.map-hint{font-size:.65rem;color:#475569;margin-left:.5rem;font-weight:400;text-transform:none;letter-spacing:0}
.map-link{margin-left:auto;font-size:.7rem;color:#06b6d4;text-decoration:none;font-weight:600;text-transform:none;letter-spacing:0}
.map-link:hover{color:#a5f3fc}
.inline-map{flex:1;min-height:300px;width:100%;border-radius:.4rem;overflow:hidden}
.map-popup{position:absolute;top:2.5rem;left:.5rem;width:200px;background:rgba(15,23,42,0.97);border:1px solid rgba(6,182,212,0.3);border-radius:.6rem;padding:.75rem;z-index:20;box-shadow:0 8px 24px rgba(0,0,0,0.5)}
.mp-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:.5rem}
.mp-city{font-size:.9rem;font-weight:700;color:#06b6d4}
.mp-close{background:none;border:none;color:#64748b;cursor:pointer;font-size:1rem;line-height:1}
.mp-close:hover{color:#e2e8f0}
.mp-body{display:flex;flex-direction:column;gap:.25rem;font-size:.78rem;color:#94a3b8;margin-bottom:.6rem}
.mp-actions{display:flex;gap:.4rem}
.mp-actions button{flex:1;padding:.3rem;background:rgba(6,182,212,0.1);border:1px solid rgba(6,182,212,0.25);border-radius:.35rem;color:#06b6d4;font-size:.72rem;cursor:pointer;transition:all .2s}
.mp-actions button:hover{background:rgba(6,182,212,0.2)}
.ticker-wrap{flex:1;overflow:hidden}
.ticker{display:inline-flex;white-space:nowrap;animation:ticker 30s linear infinite;font-size:.72rem;color:#64748b}
.ticker:hover{animation-play-state:paused}
@keyframes ticker{from{transform:translateX(100vw)}to{transform:translateX(-100%)}}

/* 滚动条 */
.col-left::-webkit-scrollbar,.col-right::-webkit-scrollbar{width:3px}
.col-left::-webkit-scrollbar-thumb,.col-right::-webkit-scrollbar-thumb{background:rgba(125,211,252,0.22);border-radius:2px}
.rank-panel{min-height:220px}
.panel-hd-split{justify-content:space-between}
.rank-link{font-size:.68rem;color:#93c5fd;text-decoration:none;font-weight:600;text-transform:none;letter-spacing:0}
.rank-link:hover{color:#dbeafe}
.rank-toolbar{display:grid;grid-template-columns:1fr 1fr;gap:.45rem;margin-bottom:.55rem}
.rank-month,.rank-metric{width:100%;padding:.45rem .6rem;background:rgba(7,15,26,0.62);border:1px solid rgba(125,211,252,0.16);border-radius:.45rem;color:#dbeafe;font-size:.78rem;outline:none;cursor:pointer}
.rank-meta{display:flex;justify-content:space-between;gap:.5rem;margin-bottom:.55rem;font-size:.68rem;color:#7dd3fc}
.rank-list{display:flex;flex-direction:column;gap:.45rem;max-height:200px;overflow-y:auto;padding-right:.15rem}
.rank-row{display:flex;align-items:center;gap:.55rem;padding:.42rem .5rem;border-radius:.55rem;background:rgba(125,211,252,0.05);border:1px solid rgba(125,211,252,0.08)}
.rank-order{width:1.5rem;height:1.5rem;border-radius:50%;display:flex;align-items:center;justify-content:center;background:rgba(148,163,184,0.15);color:#cbd5e1;font-size:.72rem;font-weight:700;flex-shrink:0}
.rank-order.top3{background:linear-gradient(135deg,rgba(56,189,248,0.3),rgba(167,139,250,0.26));color:#f8fafc;box-shadow:0 0 16px rgba(56,189,248,0.14)}
.rank-main{flex:1;min-width:0}
.rank-topline{display:flex;justify-content:space-between;gap:.5rem;font-size:.77rem;margin-bottom:.28rem}
.rank-city{font-weight:700;color:#e2e8f0}
.rank-value{color:#7dd3fc;font-weight:700;white-space:nowrap}
.rank-bar-wrap{height:.36rem;background:rgba(255,255,255,0.05);border-radius:999px;overflow:hidden}
.rank-bar{height:100%;border-radius:999px}
.rank-empty{padding:1.2rem .4rem;text-align:center;color:#94a3b8;font-size:.8rem}

/* 7天预报面板 */
.fc-panel-city-row{display:flex;align-items:center;justify-content:space-between;margin-bottom:.6rem;gap:.4rem}
.fc-city-sel{flex:1;padding:.35rem .5rem;background:rgba(2,9,23,0.8);border:1px solid rgba(6,182,212,0.2);border-radius:.4rem;color:#e2e8f0;font-size:.78rem;outline:none;cursor:pointer}
.fc-full-link{font-size:.7rem;color:#8b5cf6;text-decoration:none;font-weight:600;white-space:nowrap}
.fc-full-link:hover{color:#a78bfa}
.fc-loading,.fc-empty{text-align:center;color:#64748b;font-size:.78rem;padding:.5rem}
.fc-list{display:flex;flex-direction:column;gap:.2rem}
.fc-row{display:grid;grid-template-columns:20px 26px 42px 1fr 28px 28px;align-items:center;gap:.4rem;padding:.35rem .4rem;border-radius:.4rem;transition:background .2s}
.fc-row:hover{background:rgba(139,92,246,0.07)}
.fc-today{background:rgba(139,92,246,0.08);border:1px solid rgba(139,92,246,0.15)}
.fc-idx{font-size:.65rem;color:#64748b;font-weight:600;text-align:center}
.fc-icon-sm{font-size:1.1rem;text-align:center;text-shadow:0 0 6px currentColor}
.fc-label-sm{font-size:.65rem;color:#94a3b8;text-align:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fc-bar-sm{flex:1;height:6px;background:rgba(148,163,184,0.06);border-radius:3px;position:relative;min-width:40px}
.fc-bar-fill-sm{position:absolute;left:0;right:0;background:linear-gradient(90deg,#06b6d4,#8b5cf6);border-radius:3px}
.fc-max{font-size:.72rem;font-weight:700;color:#fca5a5;text-align:right}
.fc-min{font-size:.72rem;color:#67e8f9;text-align:right}
</style>
