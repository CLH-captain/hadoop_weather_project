<template>
  <div class="page">
    <nav class="nav">
      <router-link to="/dashboard" class="back">← 返回大屏</router-link>
      <h2>⚠️ 预警中心</h2>
      <div></div>
    </nav>
    <div class="content">
      <div class="filter-bar">
        <select v-model="selectedCity" @change="fetchWarnings" class="sel">
          <option value="">全部城市</option>
          <option v-for="c in cities" :key="c" :value="c">{{ c }}</option>
        </select>
        <span class="count">共 {{ warnings.length }} 条预警</span>
      </div>
      <div class="warn-grid">
        <div class="warn-card" v-for="w in warnings" :key="w.id"
          :class="getWarnClass(w)"
          @mouseenter="w.hover=true" @mouseleave="w.hover=false">
          <div class="wc-head">
            <span class="wc-icon">{{ getWarnIcon(w) }}</span>
            <span class="wc-city">{{ w.city }}</span>
            <span class="wc-date">{{ w.date }}</span>
          </div>
          <div class="wc-type">{{ w.day_weather || (w.is_extreme_heat ? '极端高温(P95)' : '极端事件') }}</div>
          <div class="wc-stats">
            <span>🌡 {{ w.max_temp }}°C / {{ w.min_temp }}°C</span>
            <span v-if="w.humidity">💧 {{ w.humidity }}%</span>
            <span v-if="w.precipitation">🌧 {{ w.precipitation }}mm</span>
          </div>
          <div class="wc-badge" :class="getBadgeClass(w)">{{ getBadgeText(w) }}</div>
        </div>
      </div>
      <div v-if="loading" class="loading">加载中...</div>
      <div v-if="!loading && warnings.length===0" class="empty">✅ 暂无预警数据</div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'

const warnings = ref([])
const cities = ref([])
const selectedCity = ref('')
const loading = ref(false)

const fetchWarnings = async () => {
  loading.value = true
  try {
    const res = await axios.get('/api/data/warnings')
    if (res.data.status === 'success') {
      let data = res.data.data.map((w, i) => ({ ...w, id: i, hover: false }))
      if (selectedCity.value) data = data.filter(w => w.city === selectedCity.value)
      warnings.value = data
    }
  } catch (e) { console.error(e) }
  loading.value = false
}

const fetchCities = async () => {
  try {
    const res = await axios.get('/api/data/cities')
    if (res.data.status === 'success') cities.value = res.data.data
  } catch (e) {}
}

const getWarnClass = (w) => {
  const weather = w.day_weather || ''
  const temp = w.max_temp || 0
  if (w.is_extreme_heat === 1) return 'warn-red'
  if (w.is_extreme_disaster === 1) return 'warn-orange'
  if (weather.includes('暴雨') || weather.includes('暴雪') || weather.includes('龙卷风')) return 'warn-red'
  if (temp > 40 || temp < -20) return 'warn-red'
  
  // 橙色预警：严重天气
  if (weather.includes('大雨') || weather.includes('大雪') || weather.includes('冰雹') || weather.includes('雷电')) return 'warn-orange'
  if (temp > 38 || temp < -15) return 'warn-orange'
  if (weather.includes('大风')) return 'warn-orange'
  
  // 黄色预警：一般天气
  if (weather.includes('雨') || weather.includes('雪') || weather.includes('风')) return 'warn-yellow'
  if (temp > 35 || temp < -10) return 'warn-yellow'
  
  // 蓝色预警：轻微天气
  return 'warn-blue'
}

const getWarnIcon = (w) => {
  const weather = w.day_weather || ''
  const temp = w.max_temp || 0
  
  if (weather.includes('暴雨')) return '🌊'
  if (weather.includes('暴雪')) return '❄️'
  if (weather.includes('龙卷风')) return '🌪️'
  if (weather.includes('冰雹')) return '🧊'
  if (weather.includes('雷电')) return '⛈️'
  if (weather.includes('大雨')) return '🌧️'
  if (weather.includes('大雪')) return '🌨️'
  if (weather.includes('大风')) return '💨'
  if (temp > 38) return '🔥'
  if (temp < -15) return '❄️'
  if (weather.includes('雾')) return '🌫️'
  return '⚠️'
}

const getBadgeClass = (w) => {
  const cls = getWarnClass(w)
  if (cls === 'warn-red') return 'badge-red'
  if (cls === 'warn-orange') return 'badge-orange'
  if (cls === 'warn-yellow') return 'badge-yellow'
  return 'badge-blue'
}

const getBadgeText = (w) => {
  if (w.is_extreme_heat === 1) return '🔴 Spark·极端高温'
  if (w.is_extreme_disaster === 1) return '🟠 Spark·极端灾害'
  const cls = getWarnClass(w)
  if (cls === 'warn-red') return '🔴 红色预警'
  if (cls === 'warn-orange') return '🟠 橙色预警'
  if (cls === 'warn-yellow') return '🟡 黄色预警'
  return '🔵 蓝色预警'
}

onMounted(() => {
  fetchCities()
  fetchWarnings()
})
</script>

<style scoped>
*{margin:0;padding:0;box-sizing:border-box}
.page{min-height:100vh;background:#020917;color:#e2e8f0;font-family:'Segoe UI',system-ui,sans-serif}
.nav{display:flex;align-items:center;justify-content:space-between;padding:1rem 1.5rem;background:rgba(15,23,42,0.9);border-bottom:1px solid rgba(6,182,212,0.2)}
.back{color:#06b6d4;text-decoration:none;font-weight:600;transition:color .2s}
.back:hover{color:#a5f3fc}
.nav h2{font-size:1.2rem;font-weight:700}
.content{padding:1.5rem}
.filter-bar{display:flex;align-items:center;gap:1rem;margin-bottom:1.5rem}
.sel{padding:.5rem 1rem;background:rgba(15,23,42,0.9);border:1px solid rgba(6,182,212,0.3);border-radius:.5rem;color:#e2e8f0;font-size:.85rem;cursor:pointer}
.count{font-size:.85rem;color:#64748b}
.warn-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:1rem}
.warn-card{padding:1rem;border-radius:.75rem;border:1px solid rgba(255,255,255,0.08);background:rgba(15,23,42,0.8);position:relative;transition:all .3s;cursor:default}
.warn-card:hover{transform:translateY(-3px);box-shadow:0 8px 24px rgba(0,0,0,0.4)}
.warn-red{border-left:3px solid #ef4444}
.warn-orange{border-left:3px solid #f97316}
.warn-yellow{border-left:3px solid #eab308}
.warn-blue{border-left:3px solid #06b6d4}
.warn-red:hover{background:rgba(239,68,68,0.1);border-left-color:#dc2626}
.warn-orange:hover{background:rgba(249,115,22,0.1);border-left-color:#ea580c}
.warn-yellow:hover{background:rgba(234,179,8,0.1);border-left-color:#ca8a04}
.warn-blue:hover{background:rgba(6,182,212,0.1);border-left-color:#0891b2}
.wc-head{display:flex;align-items:center;gap:.5rem;margin-bottom:.5rem}
.wc-icon{font-size:1.3rem}
.wc-city{font-weight:700;font-size:.9rem;flex:1}
.wc-date{font-size:.7rem;color:#64748b}
.wc-type{font-size:1rem;font-weight:600;margin-bottom:.6rem;color:#f59e0b}
.wc-stats{display:flex;gap:.75rem;font-size:.75rem;color:#94a3b8;flex-wrap:wrap;margin-bottom:.6rem}
.wc-badge{display:inline-block;font-size:.65rem;font-weight:700;padding:.2rem .6rem;border-radius:.3rem}
.badge-red{background:rgba(239,68,68,0.2);color:#fca5a5;border:1px solid rgba(239,68,68,0.4)}
.badge-orange{background:rgba(249,115,22,0.2);color:#fdba74;border:1px solid rgba(249,115,22,0.4)}
.badge-yellow{background:rgba(234,179,8,0.2);color:#fde047;border:1px solid rgba(234,179,8,0.4)}
.badge-blue{background:rgba(6,182,212,0.2);color:#67e8f9;border:1px solid rgba(6,182,212,0.4)}
.loading,.empty{text-align:center;padding:3rem;color:#64748b;font-size:1rem}
</style>
