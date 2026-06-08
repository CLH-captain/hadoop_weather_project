<template>
  <div class="rank-page">
    <nav class="rank-nav">
      <router-link to="/dashboard" class="back-link">← 返回大屏</router-link>
      <div class="nav-title-wrap">
        <h2>🏙️ 历史月度城市排名</h2>
        <p>按月份查看不同城市在空气与天气指标上的历史排名</p>
      </div>
      <div class="nav-actions">
        <input v-model="rankMonth" @change="fetchRank" type="month" class="ctrl month">
        <select v-model="rankMetric" @change="fetchRank" class="ctrl select">
          <option v-for="m in rankMetrics" :key="m.value" :value="m.value">{{ m.label }}</option>
        </select>
        <select v-model="rankLimit" @change="fetchRank" class="ctrl select small">
          <option :value="10">TOP 10</option>
          <option :value="20">TOP 20</option>
          <option :value="30">TOP 30</option>
        </select>
      </div>
    </nav>

    <main class="rank-main">
      <section class="hero-card">
        <div>
          <div class="eyebrow">MONTHLY CITY RANK</div>
          <h1>{{ rankMeta.metricLabel }}</h1>
          <p>
            统计月份：<strong>{{ rankMeta.month || rankMonth }}</strong>
            <span class="sep">•</span>
            排名数量：<strong>{{ customRank.length }}</strong>
            <span class="sep">•</span>
            排序方式：<strong>{{ rankMeta.order === 'DESC' ? '数值越高越靠前' : '数值越低越靠前' }}</strong>
          </p>
        </div>
        <div class="hero-badge">
          <span class="badge-label">当前指标</span>
          <span class="badge-value">{{ rankMeta.metricLabel }}</span>
        </div>
      </section>

      <section class="content-grid">
        <div class="side-card summary-card">
          <div class="card-head">概览信息</div>
          <div class="summary-list">
            <div class="summary-item">
              <span>月份</span>
              <strong>{{ rankMeta.month || rankMonth }}</strong>
            </div>
            <div class="summary-item">
              <span>指标</span>
              <strong>{{ rankMeta.metricLabel }}</strong>
            </div>
            <div class="summary-item">
              <span>单位</span>
              <strong>{{ rankMeta.unit || '无' }}</strong>
            </div>
            <div class="summary-item">
              <span>上榜城市</span>
              <strong>{{ customRank.length }} 个</strong>
            </div>
          </div>

          <div class="tips-block">
            <div class="tips-head">
              <span class="tips-kicker">LIFESTYLE NOTES</span>
              <h3>{{ activeTips.title }}</h3>
              <p>{{ activeTips.subtitle }}</p>
            </div>
            <div class="tips-list">
              <div class="tip-card" v-for="tip in activeTips.items" :key="tip.title">
                <div class="tip-icon">{{ tip.icon }}</div>
                <div class="tip-content">
                  <div class="tip-title">{{ tip.title }}</div>
                  <div class="tip-text">{{ tip.text }}</div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="main-card ranking-card">
          <div class="card-head card-head-split">
            <span>城市排名列表</span>
            <button class="refresh-btn" @click="fetchRank">刷新</button>
          </div>

          <div v-if="rankLoading" class="empty-state">正在加载排名数据...</div>
          <div v-else-if="!customRank.length" class="empty-state">该月份暂无排名数据</div>
          <div v-else class="full-rank-list">
            <div class="full-rank-row" v-for="(item, idx) in customRank" :key="`${item.city}-${idx}`">
              <div class="full-rank-order" :class="{ top3: idx < 3 }">{{ idx + 1 }}</div>
              <div class="full-rank-main">
                <div class="full-rank-topline">
                  <div class="full-rank-city-wrap">
                    <span class="full-rank-city">{{ item.city }}</span>
                    <span class="full-rank-count">{{ item.record_count }} 条记录</span>
                  </div>
                  <span class="full-rank-value">{{ formatRankValue(item.metric_value) }}{{ rankMeta.unit }}</span>
                </div>
                <div class="full-rank-bar-wrap">
                  <div class="full-rank-bar" :style="{ width: `${rankBarWidth(item.metric_value)}%` }"></div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>
    </main>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import axios from 'axios'

const rankMonth = ref('2025-02')
const rankMetric = ref('aqi')
const rankLimit = ref(20)
const rankLoading = ref(false)
const customRank = ref([])
const rankMetrics = [
  { value: 'aqi', label: '空气质量 · AQI' },
  { value: 'pm25', label: '空气质量 · PM2.5' },
  { value: 'pm10', label: '空气质量 · PM10' },
  { value: 'precipitation', label: '天气 · 降雨量' },
  { value: 'humidity', label: '天气 · 湿度' },
  { value: 'max_temp', label: '天气 · 最高温' }
]
const rankMeta = ref({ metricLabel: 'AQI月均值', unit: '', month: '2025-02', order: 'ASC' })

const tipsByMetric = {
  aqi: {
    title: '空气观测小贴士',
    subtitle: '适合通勤、运动与室内换气安排的轻量建议。',
    items: [
      { icon: '🌿', title: '通风节奏', text: '若月均 AQI 偏低，可优先安排晨间短时通风；若排名靠后，建议减少午后长时间开窗。' },
      { icon: '🏃', title: '运动建议', text: '空气质量较优的城市更适合慢跑与骑行；空气偏弱时，更推荐室内拉伸或低强度训练。' },
      { icon: '😷', title: '出行装备', text: '跨城出差或早晚通勤时，可准备轻薄口罩与润喉水，体感会明显更舒适。' }
    ]
  },
  pm25: {
    title: '细颗粒防护贴士',
    subtitle: '更关注呼吸舒适度、清洁频率与日常敏感场景。',
    items: [
      { icon: '🪟', title: '开窗时段', text: '优先选择空气更稳定的上午时段短时通风，避免在道路高峰期长时间开窗。' },
      { icon: '🫧', title: '居家清洁', text: '细颗粒偏高月份建议提高桌面、窗沿与织物表面的除尘频率。' },
      { icon: '☁️', title: '敏感人群', text: '鼻炎、咽喉敏感或儿童老人，更适合提前准备加湿与净化设备。' }
    ]
  },
  pm10: {
    title: '扬尘观察贴士',
    subtitle: '适用于春季多风、干燥或路面扬尘相对明显的月份。',
    items: [
      { icon: '🧴', title: '护肤保湿', text: '空气偏干且颗粒偏粗时，外出后及时清洁面部并补水，体感会舒服很多。' },
      { icon: '👓', title: '眼部舒适', text: '佩戴眼镜或隐形时，可准备润眼液，减少风尘环境中的干涩感。' },
      { icon: '🚲', title: '骑行路线', text: '通勤尽量绕开施工路段与主干道，选择绿化更多的支路通常更舒适。' }
    ]
  },
  precipitation: {
    title: '降雨生活灵感',
    subtitle: '从洗晒、通勤到周末节奏，给这个月份一点温柔安排。',
    items: [
      { icon: '☔', title: '通勤提醒', text: '降雨量靠前城市建议常备折叠伞和防水鞋套，临时出门会从容很多。' },
      { icon: '🧺', title: '洗晒安排', text: '连续湿润月份更适合分批洗晒，配合除湿或烘干，衣物气味会更清爽。' },
      { icon: '☕', title: '周末氛围', text: '雨多的月份适合安排咖啡馆、展馆或夜间观影，城市情绪会变得很迷人。' }
    ]
  },
  humidity: {
    title: '湿度体感指南',
    subtitle: '围绕舒适度、收纳与空间状态的轻建议。',
    items: [
      { icon: '💧', title: '体感管理', text: '湿度较高时，透气面料和浅色穿搭会更轻松，室内也适合保持温和通风。' },
      { icon: '🪵', title: '居家收纳', text: '书籍、相机和换季衣物建议配合防潮盒或干燥剂，质感会保持得更好。' },
      { icon: '🕯️', title: '空间氛围', text: '雨季和高湿月份很适合搭配木质香、暖灯和低饱和配色，居家感会很治愈。' }
    ]
  },
  max_temp: {
    title: '温度穿搭备忘',
    subtitle: '适合结合高温排名，安排补水、出行与日间节奏。',
    items: [
      { icon: '🧃', title: '补水频率', text: '高温排名靠前的城市，建议把补水拆成少量多次，下午时段更要注意。' },
      { icon: '🧢', title: '外出装备', text: '遮阳帽、薄防晒外套和轻量随行扇，比单纯躲空调更容易保持舒适。' },
      { icon: '🌇', title: '活动时间', text: '高温月份更适合把散步、拍照和夜跑放到傍晚，城市会呈现另一种温柔感。' }
    ]
  }
}

const activeTips = computed(() => tipsByMetric[rankMetric.value] || tipsByMetric.aqi)


const formatRankValue = (value) => Number(value || 0).toFixed(rankMetric.value === 'aqi' ? 0 : 1)

const rankBarWidth = (value) => {
  if (!customRank.value.length) return 0
  const nums = customRank.value.map(item => Number(item.metric_value || 0))
  const max = Math.max(...nums, 1)
  return Math.max(8, (Number(value || 0) / max) * 100)
}

const fetchRank = async () => {
  rankLoading.value = true
  try {
    const res = await axios.get('/api/data/custom-rank', {
      params: {
        month: rankMonth.value,
        metric: rankMetric.value,
        limit: rankLimit.value
      }
    })
    if (res.data.status === 'success') {
      customRank.value = res.data.data || []
      rankMeta.value = {
        metricLabel: res.data.metric_label,
        unit: res.data.unit || '',
        month: res.data.month || rankMonth.value,
        order: res.data.order || 'ASC'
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

onMounted(async () => {
  try {
    const res = await axios.get('/api/data/overview')
    if (res.data.status === 'success' && res.data.data?.date_to) {
      rankMonth.value = String(res.data.data.date_to).slice(0, 7)
    }
  } catch {}
  fetchRank()
})
</script>

<style scoped>
*{margin:0;padding:0;box-sizing:border-box}
.rank-page{
  min-height:100vh;
  color:#d9e7f7;
  background:
    radial-gradient(circle at top left, rgba(125,211,252,0.14), transparent 24%),
    radial-gradient(circle at top right, rgba(196,181,253,0.14), transparent 22%),
    linear-gradient(180deg,#0b1320 0%,#101a2b 100%);
  font-family:'Segoe UI',system-ui,sans-serif;
}
.rank-nav{
  position:sticky;top:0;z-index:10;
  display:grid;grid-template-columns:auto 1fr auto;align-items:center;gap:1rem;
  padding:1rem 1.4rem;
  background:rgba(13,21,34,0.72);
  border-bottom:1px solid rgba(186,230,253,0.12);
  backdrop-filter:blur(14px);
}
.back-link{color:#9bd1ff;text-decoration:none;font-weight:600;font-size:.92rem}
.back-link:hover{color:#d8efff}
.nav-title-wrap h2{font-size:1.18rem;font-weight:700;color:#edf6ff;margin-bottom:.2rem}
.nav-title-wrap p{font-size:.78rem;color:#9fb3c8}
.nav-actions{display:flex;gap:.65rem;flex-wrap:wrap;justify-content:flex-end}
.ctrl{
  height:40px;padding:0 .85rem;border-radius:.7rem;outline:none;
  border:1px solid rgba(191,219,254,0.14);
  background:rgba(21,32,48,0.68);color:#e6f0fb;font-size:.86rem;
}
.ctrl.small{min-width:92px}
.rank-main{padding:1.2rem}
.hero-card{
  display:flex;justify-content:space-between;align-items:center;gap:1rem;
  padding:1.3rem 1.4rem;margin-bottom:1rem;border-radius:1.15rem;
  background:linear-gradient(135deg, rgba(147,197,253,0.10), rgba(196,181,253,0.08));
  border:1px solid rgba(191,219,254,0.14);
  box-shadow:0 16px 40px rgba(0,0,0,0.12);
}
.eyebrow{font-size:.72rem;letter-spacing:.18em;color:#9fc4ea;margin-bottom:.45rem}
.hero-card h1{font-size:1.48rem;color:#f3f8ff;margin-bottom:.35rem}
.hero-card p{font-size:.86rem;color:#afc2d8}
.sep{margin:0 .55rem;color:#6782a1}
.hero-badge{
  min-width:220px;padding:1rem 1.1rem;border-radius:1rem;
  background:rgba(234,244,255,0.06);border:1px solid rgba(219,234,254,0.12);
  display:flex;flex-direction:column;gap:.4rem;
}
.badge-label{font-size:.72rem;color:#9bb1ca}
.badge-value{font-size:1.04rem;font-weight:700;color:#eef6ff}
.content-grid{display:grid;grid-template-columns:280px 1fr;gap:1rem}
.side-card,.main-card{
  border-radius:1rem;
  background:rgba(18,28,43,0.72);
  border:1px solid rgba(191,219,254,0.12);
  box-shadow:0 14px 34px rgba(0,0,0,0.10);
}
.summary-card{padding:1rem;display:flex;flex-direction:column;gap:1rem}
.ranking-card{padding:1rem}
.card-head{
  font-size:.9rem;font-weight:700;color:#dcecff;
  padding-bottom:.85rem;margin-bottom:.95rem;
  border-bottom:1px solid rgba(191,219,254,0.10);
}
.card-head-split{display:flex;align-items:center;justify-content:space-between}
.summary-list{display:flex;flex-direction:column;gap:.7rem}
.summary-item{
  display:flex;justify-content:space-between;align-items:center;
  padding:.85rem .9rem;border-radius:.85rem;
  background:rgba(228,240,255,0.04);
  border:1px solid rgba(191,219,254,0.08);
  color:#aac0d7;font-size:.84rem;
}
.summary-item strong{color:#f2f7fd;font-size:.9rem}
.tips-block{
  margin-top:.2rem;padding:1rem;border-radius:1rem;
  background:linear-gradient(180deg, rgba(219,234,254,0.06), rgba(196,181,253,0.05));
  border:1px solid rgba(191,219,254,0.10);
}
.tips-head{margin-bottom:.85rem}
.tips-kicker{display:inline-block;font-size:.66rem;letter-spacing:.18em;color:#9fc4ea;margin-bottom:.45rem}
.tips-head h3{font-size:1rem;color:#eef6ff;margin-bottom:.35rem}
.tips-head p{font-size:.76rem;line-height:1.55;color:#9db1c9}
.tips-list{display:flex;flex-direction:column;gap:.7rem}
.tip-card{
  display:flex;gap:.7rem;align-items:flex-start;padding:.85rem .8rem;border-radius:.9rem;
  background:rgba(236,245,255,0.05);border:1px solid rgba(191,219,254,0.08);
}
.tip-icon{
  width:2rem;height:2rem;flex-shrink:0;border-radius:.7rem;
  display:flex;align-items:center;justify-content:center;font-size:1rem;
  background:linear-gradient(135deg, rgba(125,211,252,0.26), rgba(196,181,253,0.22));
  box-shadow:inset 0 1px 0 rgba(255,255,255,0.08);
}
.tip-content{min-width:0}
.tip-title{font-size:.82rem;font-weight:700;color:#eef6ff;margin-bottom:.22rem}
.tip-text{font-size:.74rem;line-height:1.6;color:#9fb3c8}
.refresh-btn{
  padding:.42rem .85rem;border:none;border-radius:.7rem;cursor:pointer;
  background:rgba(147,197,253,0.14);color:#dfeeff;font-weight:600;
}
.refresh-btn:hover{background:rgba(147,197,253,0.22)}
.empty-state{
  min-height:420px;display:flex;align-items:center;justify-content:center;
  color:#9ab1c8;font-size:.95rem;
}
.full-rank-list{display:flex;flex-direction:column;gap:.75rem;max-height:72vh;overflow-y:auto;padding-right:.2rem}
.full-rank-row{
  display:flex;align-items:center;gap:.8rem;padding:.95rem 1rem;border-radius:1rem;
  background:rgba(234,244,255,0.04);
  border:1px solid rgba(191,219,254,0.08);
}
.full-rank-order{
  width:2.2rem;height:2.2rem;flex-shrink:0;border-radius:50%;
  display:flex;align-items:center;justify-content:center;
  background:rgba(148,163,184,0.16);color:#dce7f4;font-weight:800;
}
.full-rank-order.top3{
  background:linear-gradient(135deg, rgba(125,211,252,0.30), rgba(196,181,253,0.30));
  color:#fff;
}
.full-rank-main{flex:1;min-width:0}
.full-rank-topline{display:flex;justify-content:space-between;gap:1rem;margin-bottom:.45rem}
.full-rank-city-wrap{display:flex;align-items:center;gap:.65rem;min-width:0}
.full-rank-city{font-size:1rem;font-weight:800;color:#eef6ff}
.full-rank-count{font-size:.74rem;color:#90a7c0;white-space:nowrap}
.full-rank-value{font-size:1.02rem;font-weight:800;color:#a9d7ff;white-space:nowrap}
.full-rank-bar-wrap{height:.52rem;border-radius:999px;overflow:hidden;background:rgba(255,255,255,0.05)}
.full-rank-bar{
  height:100%;border-radius:999px;
  background:linear-gradient(90deg, rgba(96,165,250,0.95), rgba(168,85,247,0.85));
  box-shadow:0 0 14px rgba(125,211,252,0.14);
}
.full-rank-list::-webkit-scrollbar{width:6px}
.full-rank-list::-webkit-scrollbar-thumb{background:rgba(191,219,254,0.24);border-radius:999px}
@media (max-width: 960px){
  .rank-nav{grid-template-columns:1fr;align-items:flex-start}
  .nav-actions{justify-content:flex-start}
  .hero-card{flex-direction:column;align-items:flex-start}
  .hero-badge{min-width:unset;width:100%}
  .content-grid{grid-template-columns:1fr}
}
</style>
