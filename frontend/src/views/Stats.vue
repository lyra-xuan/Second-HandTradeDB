<script setup>
import { computed, onMounted, ref } from 'vue'
import { api } from '../api'
import { money } from '../domain'
import StatsTrendChart from '../components/StatsTrendChart.vue'
import StatsExtras from '../components/StatsExtras.vue'

const overview = ref(null)
const categories = ref([])
const priceRanges = ref([])
const trend = ref([])
const days = ref(30)
const distribution = ref("category")
const extras = ref(null)

const loading = ref(false)
const trendLoading = ref(false)
const summaryError = ref('')
const pricesError = ref('')
const trendError = ref('')

const categoryMax = computed(() => Math.max(1, ...categories.value.map(item => item.on_sale_count)))
const priceMax = computed(() => Math.max(1, ...priceRanges.value.map(item => item.product_count)))
const metrics = computed(() => {
  const data = overview.value
  if (!data) return []
  return [
    ['校园用户', data.user_count],
    ['发布商品', data.product_total],
    ['在售好物', data.product_on_sale],
    ['完成交易', data.order_finished],
    ['累计成交额', '¥\u00a0' + money(data.trade_amount), true],
    ['订单成交率', data.finish_rate || '暂无订单'],
  ]
})

async function loadSummary() {
  summaryError.value = ''
  try {
    const [summary, distribution] = await Promise.all([
      api('/stats/overview'),
      api('/stats/categories'),
    ])
    overview.value = summary
    categories.value = distribution.items
  } catch (error) {
    summaryError.value = error.message
  }
}

async function loadPrices() {
  pricesError.value = ''
  try {
    const data = await api('/stats/price-range')
    priceRanges.value = data.items
  } catch (error) {
    pricesError.value = error.message
  }
}

async function loadTrend() {
  trendLoading.value = true
  trendError.value = ''
  try {
    const data = await api('/stats/trend?days=' + days.value)
    trend.value = data.items
  } catch (error) {
    trendError.value = error.message
  } finally {
    trendLoading.value = false
  }
}

function selectDays(value) {
  if (value === days.value || trendLoading.value) return
  days.value = value
  loadTrend()
}

async function refresh() {
  loading.value = true
  try {
    await Promise.all([loadSummary(), loadPrices(), loadTrend(), extras.value?.refresh()])
  } finally {
    loading.value = false
  }
}

onMounted(refresh)
</script>

<template>
  <div class="stats-page">
    <header class="stats-banner">
      <h1>校园数据</h1>
      <button type="button" class="refresh-stats" :disabled="loading || trendLoading" @click="refresh">
        <span aria-hidden="true">↻</span> {{ loading ? '刷新中…' : '刷新数据' }}
      </button>
    </header>

    <p v-if="summaryError" class="error" role="alert">概览加载失败：{{ summaryError }}</p>
    <section v-if="metrics.length" class="stats-metrics" aria-label="平台概览">
      <article v-for="[label, value, featured] in metrics" :key="label" class="stats-metric" :class="{ featured }">
        <span>{{ label }}</span>
        <strong>{{ typeof value === 'number' ? value.toLocaleString('zh-CN') : value }}</strong>
      </article>
    </section>
    <p v-else-if="loading && !summaryError" class="stats-state" role="status">正在加载平台概览…</p>

    <div class="stats-analysis">
      <section class="panel stats-panel trend-panel">
        <header class="chart-heading">
          <h2>发布与成交趋势</h2>
          <div class="trend-period" role="group" aria-label="统计范围">
            <button
              v-for="period in [7, 30]"
              :key="period"
              type="button"
              :aria-pressed="days === period"
              :disabled="trendLoading"
              @click="selectDays(period)"
            >近 {{ period }} 天</button>
          </div>
        </header>
        <p v-if="trendLoading" class="stats-state trend-state" role="status">正在加载趋势…</p>
        <p v-else-if="trendError" class="error" role="alert">
          {{ trendError }} <button type="button" @click="loadTrend">重试</button>
        </p>
        <StatsTrendChart v-else-if="trend.length" :items="trend" />
        <p v-else class="stats-state trend-state">暂无趋势数据</p>
      </section>
      <section class="panel stats-panel distribution-panel">
        <header class="chart-heading">
          <h2>商品分布</h2>
          <div class="trend-period" role="group" aria-label="选择商品分布类型">
            <button type="button" :aria-pressed="distribution === 'category'" @click="distribution = 'category'">分类</button>
            <button type="button" :aria-pressed="distribution === 'price'" @click="distribution = 'price'">价格</button>
          </div>
        </header>
        <section v-show="distribution === 'category'">
          <h3 class="sr-only">在售商品分类</h3>
          <p v-if="!categories.length" class="stats-state">
            {{ summaryError ? '分类数据暂不可用' : loading ? '正在加载分类…' : '暂无分类数据' }}
          </p>
          <ul v-else class="category-bars">
            <li v-for="item in categories" :key="item.category_id">
              <span>{{ item.category_name }}</span>
              <span class="category-track" aria-hidden="true">
                <span :style="{ width: (item.on_sale_count / categoryMax * 100) + '%' }"></span>
              </span>
              <strong>{{ item.on_sale_count }}<small> 件</small></strong>
            </li>
          </ul>
        </section>
        <section v-show="distribution === 'price'">
          <h3 class="sr-only">商品价格区间</h3>
          <p class="chart-caption">在售及已预订商品 · 价格单位为元</p>
          <p v-if="pricesError" class="error" role="alert">{{ pricesError }}</p>
          <ul v-else-if="priceRanges.length" class="price-bars" aria-label="各价格区间商品数">
            <li v-for="item in priceRanges" :key="item.price_range">
              <div class="price-column">
                <div class="price-stack" :style="{ '--bar-height': (item.product_count / priceMax * 100) + '%' }">
                  <strong>{{ item.product_count }}<small class="sr-only"> 件</small></strong>
                  <span class="price-bar" aria-hidden="true"></span>
                </div>
              </div>
              <span class="price-label">{{ item.price_range }}</span>
            </li>
          </ul>
          <p v-else class="stats-state">{{ loading ? '正在加载价格区间…' : '暂无价格区间数据' }}</p>
        </section>
      </section>
    </div>

    <StatsExtras ref="extras" />
  </div>
</template>

<style scoped>
.stats-page { display: grid; grid-template-columns: minmax(0, 1fr); gap: clamp(14px, 2vw, 22px); }
.stats-banner {
  position: relative;
  isolation: isolate;
  overflow: hidden;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 14px;
  min-height: 122px;
  padding: clamp(20px, 4vw, 40px);
  border-radius: 20px;
  background: linear-gradient(112deg, #142d71, #264bb3 70%, #345bd1);
  color: #fff;
}
.stats-banner::before {
  content: '';
  position: absolute;
  z-index: -1;
  inset: 0;
  background: repeating-radial-gradient(circle at 82% 125%, transparent 0 24px, #ffffff20 25px, transparent 26px 37px);
  mask-image: linear-gradient(90deg, transparent 38%, #000);
  pointer-events: none;
}
.stats-banner h1 { margin: 0; color: inherit; font-size: clamp(26px, 3vw, 36px); line-height: 1.2; }
.refresh-stats { background: #fff; border-color: transparent; color: #1a3a91; font-weight: 650; white-space: nowrap; }
.refresh-stats span { display: inline-block; margin-right: 4px; }
.stats-metrics { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 12px; }
.stats-metric { background: #fff; border: 1px solid var(--line); border-radius: 14px; padding: 15px 14px; min-width: 0; }
.stats-metric.featured { background: #edf3ff; border-color: #dce7ff; }
.stats-metric > span { display: block; color: #4d5e79; font-size: 13px; font-weight: 600; }
.stats-metric > strong {
  display: block;
  margin-top: 8px;
  color: #17294c;
  font-size: clamp(18px, 2.05vw, 28px);
  font-variant-numeric: tabular-nums;
  line-height: 1.15;
  overflow-wrap: anywhere;
}
.stats-metric.featured strong { color: #2049b9; font-size: clamp(17px, 1.65vw, 24px); }
.stats-analysis { display: grid; grid-template-columns: minmax(0, 1fr); gap: clamp(14px, 2vw, 22px); }
.stats-panel { min-width: 0; padding: clamp(15px, 2.3vw, 26px); border-radius: 16px; }
.stats-panel h2 { margin: 0 0 12px; font-size: clamp(17px, 2vw, 21px); }
.chart-heading { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px; margin-bottom: 14px; }
.chart-heading h2 { margin: 0; }
.trend-period { display: flex; gap: 4px; background: #eff3fa; padding: 4px; border-radius: 10px; }
.trend-period button { border: 1px solid transparent; background: transparent; color: #445771; padding: 6px 10px; font-size: 13px; }
.trend-period button[aria-pressed="true"] { background: #fff; color: #2147b0; border-color: #dbe4f4; }
.chart-caption { margin: -3px 0 0; color: #536580; font-size: 13px; }
.category-bars, .price-bars { list-style: none; margin: 0; padding: 0; }
.category-bars { display: grid; gap: 13px; }
.category-bars li { display: grid; grid-template-columns: 5.5em minmax(0, 1fr) 3em; align-items: center; gap: 8px; font-size: 13px; }
.category-bars strong { text-align: right; color: #193c9e; font-variant-numeric: tabular-nums; }
.category-bars small { color: #536580; font-weight: 400; }
.category-track { height: 8px; border-radius: 12px; background: #edf2fb; overflow: hidden; }
.category-track > span { display: block; height: 100%; background: linear-gradient(90deg, #5a85fa, #3456d8); border-radius: inherit; }
.price-bars { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); gap: clamp(5px, 2vw, 26px); max-width: 720px; margin: 15px auto 0; }
.price-bars li { display: grid; grid-template-rows: auto 1fr; gap: 8px; text-align: center; min-width: 0; }
.price-column { position: relative; height: 126px; display: flex; justify-content: center; align-items: end; border-bottom: 1px solid #dce5f4; padding-top: 22px; }
.price-stack { display: grid; grid-template-rows: 18px minmax(0, 1fr); align-items: end; height: calc(18px + var(--bar-height) * .8); width: min(72%, 46px); }
.price-stack strong { color: #1a5860; font-size: 13px; line-height: 18px; }
.price-bar { height: 100%; min-height: 0; background: linear-gradient(#31aca7, #087d81); border-radius: 5px 5px 0 0; }
.price-label { font-size: 12px; color: #465a76; line-height: 1.25; overflow-wrap: anywhere; }
.stats-state { margin: 0; padding: 12px; border-radius: 8px; background: #f5f7fc; color: #536580; text-align: center; }
.trend-state { min-height: 210px; display: grid; place-items: center; }
@media (min-width: 1200px) { .stats-analysis { grid-template-columns: minmax(0, 1.65fr) minmax(0, 1fr); } }
@media (max-width: 1180px) { .stats-metrics { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (max-width: 480px) {
  .stats-metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
  .stats-banner { min-height: 96px; border-radius: 14px; }
}
</style>
