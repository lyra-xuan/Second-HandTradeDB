<script setup>
import { onMounted, reactive, ref } from 'vue'
import { api } from '../api'
import { money } from '../domain'

const sections = reactive([
  { key: 'ranking', title: '热门商品榜', path: '/stats/ranking?limit=10', items: [], error: '', loading: false },
  { key: 'sellers', title: '活跃卖家榜', path: '/stats/sellers?limit=5', items: [], error: '', loading: false },
  { key: 'sales', title: '分类成交分析', path: '/stats/category-sales', items: [], error: '', loading: false },
])
const active = ref('sellers')
const number = new Intl.NumberFormat('zh-CN')
const sellerMetrics = [
  ['on_sale_count', '在售'],
  ['total_views', '浏览'],
  ['finished_orders', '成交'],
]

function avatarInitial(nickname) {
  return Array.from(nickname.trim())[0] || '卖'
}

async function load(section) {
  if (section.loading) return
  section.loading = true
  section.error = ''
  try {
    section.items = (await api(section.path)).items
  } catch (error) {
    section.error = error.message
  } finally {
    section.loading = false
  }
}

function refresh() {
  return Promise.all(sections.map(load))
}
onMounted(refresh)
defineExpose({ refresh })
</script>

<template>
  <section class="panel analysis-panel" aria-labelledby="market-analysis-title">
    <header class="analysis-header">
      <h2 id="market-analysis-title">交易分析</h2>
      <div class="analysis-tabs" role="group" aria-label="选择分析内容">
        <button v-for="section in sections" :key="section.key" type="button"
          :aria-controls="'analysis-' + section.key" :aria-pressed="active === section.key"
          @click="active = section.key">{{ section.title }}</button>
      </div>
    </header>
    <section
      v-for="section in sections"
      :key="section.key"
      :id="'analysis-' + section.key"
      v-show="active === section.key"
      class="leader-panel"
      :aria-labelledby="'leader-title-' + section.key"
    >
      <h3 :id="'leader-title-' + section.key" class="sr-only">{{ section.title }}</h3>
      <p v-if="section.loading" class="leader-state" role="status">正在加载…</p>
      <p v-else-if="section.error" class="error" role="alert">
        {{ section.error }} <button type="button" @click="load(section)">重试</button>
      </p>
      <p v-else-if="!section.items.length" class="leader-state">暂无数据</p>

      <ol v-else-if="section.key === 'ranking'" class="product-ranking" aria-label="热门商品排名">
        <li v-for="(item, index) in section.items" :key="item.product_id">
          <RouterLink :to="'/products/' + item.product_id" class="ranked-product" :class="{ featured: index === 0 }">
            <span class="product-rank" :aria-label="'第 ' + (index + 1) + ' 名'">{{ index + 1 }}</span>
            <div class="product-info">
              <strong>{{ item.title }}</strong>
              <span class="product-reach">浏览 {{ number.format(item.view_count) }} <span aria-hidden="true">·</span> 收藏 {{ number.format(item.favorite_count) }}</span>
            </div>
            <span class="product-price">¥&nbsp;{{ money(item.price) }}</span>
            <span class="product-next" aria-hidden="true">›</span>
          </RouterLink>
        </li>
      </ol>

      <div v-else-if="section.key === 'sellers'" class="seller-ranking">
        <template v-for="leader in section.items.slice(0, 1)" :key="leader.seller_id">
          <article class="seller-spotlight">
            <span class="spotlight-rank">第 1 名</span>
            <div class="spotlight-identity">
              <span class="seller-avatar" aria-hidden="true">{{ avatarInitial(leader.nickname) }}</span>
              <h4>{{ leader.nickname }}</h4>
            </div>
            <dl class="seller-metrics">
              <div v-for="[key, label] in sellerMetrics" :key="key">
                <dt>{{ label }}</dt>
                <dd>{{ number.format(leader[key]) }}</dd>
              </div>
            </dl>
          </article>
        </template>
        <table v-if="section.items.length > 1" class="seller-table" aria-label="其余活跃卖家排名">
          <thead>
            <tr><th scope="col" colspan="2">卖家</th><th v-for="[key, label] in sellerMetrics" :key="key" scope="col">{{ label }}</th></tr>
          </thead>
          <tbody>
            <tr v-for="(item, index) in section.items.slice(1)" :key="item.seller_id">
              <td class="seller-rank"><span class="sr-only">第 </span>{{ index + 2 }}<span class="sr-only"> 名</span></td>
              <th scope="row">
                <span class="seller-identity">
                  <span class="seller-avatar" aria-hidden="true">{{ avatarInitial(item.nickname) }}</span>
                  <span class="seller-name">{{ item.nickname }}</span>
                </span>
              </th>
              <td v-for="[key] in sellerMetrics" :key="key">{{ number.format(item[key]) }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-else class="table-scroll">
        <table class="data-table" :aria-label="section.title">
          <thead>
            <tr><th scope="col">分类</th><th scope="col">成交笔数</th><th scope="col">成交总额</th><th scope="col">平均成交价</th></tr>
          </thead>
          <tbody>
            <tr v-for="item in section.items" :key="item.category_name">
              <th scope="row">{{ item.category_name }}</th>
              <td>{{ item.deal_count }}</td>
              <td>¥ {{ money(item.total_amount) }}</td>
              <td>¥ {{ money(item.avg_price) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </section>
</template>

<style scoped>
.analysis-panel { min-width: 0; padding: clamp(15px, 2.3vw, 26px); border-radius: 16px; container-type: inline-size; }
.analysis-header { margin-bottom: 19px; }
.analysis-header h2 { margin: 0; font-size: clamp(19px, 2vw, 23px); }
.analysis-tabs { display: flex; gap: clamp(9px, 2vw, 22px); margin-top: 8px; border-bottom: 1px solid #e2e9f6; }
.analysis-tabs button {
  position: relative;
  min-height: 43px;
  padding: 8px 5px;
  border: 0;
  border-radius: 5px 5px 0 0;
  background: transparent;
  color: #526782;
  font-size: 13px;
  font-weight: 600;
}
.analysis-tabs button:hover { background: #f4f7ff; color: #284bb6; }
.analysis-tabs button[aria-pressed="true"] { color: #244cbe; }
.analysis-tabs button[aria-pressed="true"]::after {
  position: absolute;
  inset: auto 0 -1px;
  height: 3px;
  border-radius: 3px 3px 0 0;
  background: #3659e3;
  content: "";
}
.leader-panel { min-width: 0; }
.leader-state { color: #536580; margin: 0; }
.product-ranking { margin: 0; padding: 0; list-style: none; }
.ranked-product {
  display: grid;
  grid-template-columns: 28px minmax(0, 1fr) auto 12px;
  align-items: center;
  gap: 11px;
  padding: 10px 5px;
  border-bottom: 1px solid #edf2fa;
  font-variant-numeric: tabular-nums;
}
.product-ranking li:last-child .ranked-product { border-bottom-color: transparent; }
.ranked-product:hover { background: #f5f8ff; }
.ranked-product.featured {
  grid-template-columns: 34px minmax(0, 1fr) auto 12px;
  padding: 15px 12px;
  margin: 0 0 6px;
  border: 1px solid #dbe6ff;
  border-radius: 12px;
  background: linear-gradient(115deg, #eaf1ff, #f7f9ff);
}
.ranked-product.featured:hover { background: #e7efff; }
.product-rank {
  display: grid;
  place-items: center;
  border-radius: 6px;
  width: 23px;
  height: 23px;
  color: #455a84;
  background: #eff3fa;
  font-weight: 700;
  font-size: 12px;
}
.featured .product-rank { width: 32px; height: 32px; background: #3155cc; color: #fff; font-size: 15px; }
.product-info { min-width: 0; display: grid; gap: 4px; }
.product-info strong { overflow-wrap: anywhere; line-height: 1.35; font-size: 14px; color: #182b51; }
.product-reach { color: #526782; font-size: 12px; }
.product-price { color: #284cb2; font-weight: 700; font-size: 13px; text-align: right; white-space: nowrap; }
.product-next { color: #4b6294; font-size: 20px; line-height: 1; text-align: right; }
.seller-ranking { display: grid; gap: 16px; align-items: start; }
.seller-spotlight {
  display: grid;
  gap: 16px;
  justify-items: start;
  min-width: 0;
  padding: clamp(14px, 3cqw, 23px);
  border: 1px solid #d9e4fb;
  border-radius: 13px;
  background:
    repeating-radial-gradient(circle at top right, transparent 0 22px, #3659e309 23px 24px, transparent 25px 38px),
    linear-gradient(145deg, #f3f7ff, #eaf0ff);
}
.spotlight-rank {
  padding: 3px 9px;
  border: 1px solid #d2defa;
  border-radius: 5px;
  background: #fff;
  color: #274ab2;
  font-size: 11px;
  font-weight: 700;
}
.spotlight-identity, .seller-identity { display: flex; align-items: center; gap: 9px; min-width: 0; }
.spotlight-identity h4 { margin: 0; font-size: clamp(19px, 3cqw, 24px); overflow-wrap: anywhere; }
.seller-avatar {
  display: grid;
  flex: none;
  place-items: center;
  width: 30px;
  height: 30px;
  border-radius: 8px;
  background: #eaf0ff;
  color: #21428e;
  font-weight: 700;
  font-size: 13px;
}
.spotlight-identity .seller-avatar { width: 44px; height: 44px; border-radius: 11px; background: #3559c8; color: white; font-size: 19px; }
.seller-metrics {
  display: grid;
  width: 100%;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 7px;
  margin: 0;
  padding: 12px 0 0;
  border: 0;
  border-top: 1px solid #d5e1f9;
  font-variant-numeric: tabular-nums;
}
.seller-metrics > div { display: grid; min-width: 0; }
.seller-metrics dt { color: #526782; font-size: 11px; }
.seller-metrics dd { grid-row: 1; color: #213e80; font-size: 19px; font-weight: 700; overflow-wrap: anywhere; }
.seller-table { width: 100%; border-spacing: 0; font-variant-numeric: tabular-nums; font-size: 13px; }
.seller-table :is(th, td) { padding: 8px clamp(3px, 1.1cqw, 12px); text-align: right; border-bottom: 1px solid #edf1f8; }
.seller-table thead th { color: #526782; font-size: 12px; font-weight: 600; background: #f5f7fc; white-space: nowrap; }
.seller-table thead th:first-child { border-radius: 8px 0 0 8px; text-align: left; }
.seller-table thead th:last-child { border-radius: 0 8px 8px 0; }
.seller-table tbody th { width: 100%; text-align: left; }
.seller-table tbody td { min-width: clamp(32px, 6cqw, 70px); overflow-wrap: anywhere; }
.seller-table tbody .seller-rank { min-width: 0; padding-right: 4px; color: #526782; text-align: center; }
.seller-table tr:last-child > :is(th, td) { border-bottom: 0; }
.seller-name { overflow-wrap: anywhere; }
.table-scroll { border: 1px solid #e5ecf8; border-radius: 10px; }
.data-table { font-variant-numeric: tabular-nums; }
.data-table :is(th, td) { padding: 10px 14px; border-bottom-color: #edf2fa; }
.data-table tbody th { background: transparent; }
.data-table tr:last-child > :is(th, td) { border-bottom: 0; }
.data-table tbody tr:hover { background: #f8faff; }
@media (max-width: 420px) {
  .ranked-product, .ranked-product.featured { gap: 7px; }
}
@container (min-width: 550px) {
  .seller-ranking:has(.seller-table) { grid-template-columns: minmax(180px, 0.85fr) minmax(0, 1.65fr); gap: 22px; }
}
</style>
