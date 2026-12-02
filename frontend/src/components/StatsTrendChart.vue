<script setup>
import { computed, ref, watch } from 'vue'

const props = defineProps({ items: { type: Array, required: true } })
const plot = { left: 53, top: 18, right: 824, bottom: 184 }
const series = [
  { key: 'new_products', label: '新增商品', color: '#3659e3', dash: undefined },
  { key: 'finished_orders', label: '完成订单', color: '#087c81', dash: '6 4' },
]

const selectedIndex = ref(null)
const dailyDialog = ref(null)
const selected = computed(() => props.items[selectedIndex.value])
const displayedDay = computed(() => selected.value ?? props.items.at(-1))
watch(() => props.items, () => { selectedIndex.value = null })
const max = computed(() => Math.max(1, ...props.items.flatMap(item => [item.new_products, item.finished_orders])))
const step = computed(() => Math.max(1, Math.ceil(max.value / 4)))
const intervals = computed(() => Math.ceil(max.value / step.value))
const ticks = computed(() => Array.from({ length: intervals.value + 1 }, (_, i) => i * step.value))
const dateIndexes = computed(() => {
  const last = props.items.length - 1
  return [...new Set(Array.from({ length: 5 }, (_, i) => Math.round(last * i / 4)))]
})

function x(index) {
  const width = plot.right - plot.left
  if (props.items.length <= 1) return plot.left + width / 2
  return plot.left + index * width / (props.items.length - 1)
}
function y(value) {
  return plot.bottom - value * (plot.bottom - plot.top) / (step.value * intervals.value)
}
function points(key) {
  return props.items.map((item, index) => x(index) + ',' + y(item[key])).join(' ')
}
function selectDate(event) {
  const svg = event.currentTarget
  const transform = svg.getScreenCTM()
  if (!transform) return
  const { x: position } = new DOMPoint(event.clientX, event.clientY).matrixTransform(transform.inverse())
  const index = Math.round((position - plot.left) / (plot.right - plot.left) * (props.items.length - 1))
  selectedIndex.value = Math.max(0, Math.min(props.items.length - 1, index))
}
function moveDate(direction) {
  const last = props.items.length - 1
  const current = selectedIndex.value ?? (direction === 1 ? -1 : last + 1)
  selectedIndex.value = Math.max(0, Math.min(last, current + direction))
}

function openDailyData() {
  dailyDialog.value.showModal()
}
</script>

<template>
  <div class="trend-legend">
    <span v-for="item in series" :key="item.key">
      <i :style="{ borderColor: item.color, borderTopStyle: item.dash ? 'dashed' : 'solid' }" aria-hidden="true"></i>
      {{ item.label }}
    </span>
  </div>

  <div class="plot-content">
    <svg
      class="trend-plot"
      viewBox="0 0 860 218"
      role="img"
      aria-labelledby="stats-trend-title"
      tabindex="0"
      @pointermove="selectDate"
      @click="selectDate"
      @keydown.left.prevent="moveDate(-1)"
      @keydown.right.prevent="moveDate(1)"
      @keydown.esc="selectedIndex = null"
    >
      <title id="stats-trend-title">每日新增商品和完成订单走势，可用左右方向键查看日期</title>
      <defs>
        <linearGradient id="stats-trend-area" x2="0%" y2="100%">
          <stop offset="0%" stop-color="#4169ec" stop-opacity=".19" />
          <stop offset="100%" stop-color="#4169ec" stop-opacity=".02" />
        </linearGradient>
      </defs>
      <g v-for="tick in ticks" :key="tick">
        <line :x1="plot.left" :x2="plot.right" :y1="y(tick)" :y2="y(tick)" stroke="#e1e9f5" />
        <text :x="plot.left - 10" :y="y(tick) + 4" text-anchor="end">{{ tick }}</text>
      </g>
      <polygon
        v-if="items.length > 1"
        :points="x(0) + ',' + plot.bottom + ' ' + points('new_products') + ' ' + x(items.length - 1) + ',' + plot.bottom"
        fill="url(#stats-trend-area)"
      />
      <text v-for="index in dateIndexes" :key="index" :x="x(index)" :y="plot.bottom + 23" text-anchor="middle">
        {{ items[index].stat_date }}
      </text>
      <line
        v-if="selected"
        :x1="x(selectedIndex)" :x2="x(selectedIndex)" :y1="plot.top" :y2="plot.bottom"
        stroke="#8b9fbf" stroke-dasharray="3 4"
      />
      <g v-for="item in series" :key="item.key">
        <polyline
          :points="points(item.key)" fill="none" :stroke="item.color" :stroke-dasharray="item.dash"
          stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"
        />
        <circle
          v-if="selected || items.length === 1"
          :cx="x(selectedIndex ?? 0)" :cy="y((selected ?? items[0])[item.key])"
          r="5" :fill="item.color" stroke="#fff" stroke-width="1.6" vector-effect="non-scaling-stroke"
        />
      </g>
    </svg>
    <p v-if="displayedDay" class="selected-date">
      <strong>{{ displayedDay.stat_date }}</strong>
      <span>新增商品 {{ displayedDay.new_products }} 件</span>
      <span>完成订单 {{ displayedDay.finished_orders }} 笔</span>
    </p>
  </div>

  <button type="button" class="daily-data-trigger" aria-haspopup="dialog" @click="openDailyData">
    查看每日数据
  </button>
  <dialog ref="dailyDialog" class="daily-data-dialog" aria-labelledby="daily-data-title">
    <header class="daily-data-header">
      <h3 id="daily-data-title">每日数据</h3>
      <form method="dialog">
        <button type="submit" autofocus>关闭</button>
      </form>
    </header>
    <div class="daily-data-table" role="region" aria-label="每日数据表格" tabindex="0">
      <table class="data-table">
        <thead><tr><th scope="col">日期</th><th scope="col">新增商品</th><th scope="col">完成订单</th></tr></thead>
        <tbody>
          <tr v-for="item in items" :key="item.stat_date">
            <th scope="row">{{ item.stat_date }}</th><td>{{ item.new_products }}</td><td>{{ item.finished_orders }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </dialog>
</template>

<style scoped>
.trend-legend { display: flex; gap: 16px; flex-wrap: wrap; color: #465a76; font-size: 13px; margin-bottom: 10px; }
.trend-legend span { display: inline-flex; align-items: center; gap: 7px; }
.trend-legend i { width: 22px; border-top-width: 3px; }
.plot-content { border-radius: 12px; background: #f8faff; border: 1px solid #edf2fb; padding: 8px 0; }
.trend-plot { display: block; width: 100%; max-width: 1020px; margin: 0 auto; }
.trend-plot:focus-visible { outline: 2px solid #3659e3; outline-offset: -2px; border-radius: 10px; }
.trend-plot text { fill: #536580; font-size: 14px; font-variant-numeric: tabular-nums; }
.selected-date { margin: 0; padding: 0 12px 4px; display: flex; gap: 4px 14px; justify-content: center; flex-wrap: wrap; font-size: 13px; color: #465a76; }
.daily-data-trigger { margin-top: 13px; padding: 7px 12px; font-size: 13px; color: #294cc8; }
.daily-data-dialog {
  width: min(540px, calc(100% - 32px));
  max-width: none;
  max-height: min(560px, 85dvh);
  padding: 0;
  border: 1px solid #dce5f5;
  border-radius: 14px;
  background: #fff;
  color: #24324b;
  box-shadow: 0 16px 48px #23396c30;
  color-scheme: light;
}
.daily-data-dialog[open] { display: flex; flex-direction: column; }
.daily-data-dialog::backdrop { background: #23345760; }
.daily-data-header { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 14px 18px; }
.daily-data-header h3 { margin: 0; font-size: 19px; }
.daily-data-header button { padding: 6px 12px; font-size: 13px; }
.daily-data-table { min-height: 0; overflow: auto; }
.daily-data-table:focus-visible { outline: 2px solid #3659e3; outline-offset: -2px; }
.daily-data-table thead th { position: sticky; top: 0; background: #eef3ff; }
.daily-data-table th, .daily-data-table td { padding: 9px clamp(9px, 3vw, 18px); font-variant-numeric: tabular-nums; }
.daily-data-table tbody th { background: transparent; }
.daily-data-table :is(th, td):not(:first-child) { text-align: right; }
.daily-data-table tbody tr:last-child > * { border-bottom: 0; }
@media (max-width: 700px) { .trend-plot text { font-size: 21px; } }
</style>
