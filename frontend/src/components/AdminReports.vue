<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../api'
import { date } from '../domain'
import ConfirmDialog from './ConfirmDialog.vue'

const statuses = { 0: '待处理', 1: '已处理', 2: '已驳回' }
const pageSize = 20
const status = ref('0')
const page = ref(1)
const total = ref(0)
const reports = ref([])
const loading = ref(false)
const saving = ref(false)
const loadError = ref('')
const actionError = ref('')
const notice = ref('')
const pending = ref(null)

async function load(nextPage = 1) {
  if (loading.value) return
  loading.value = true
  loadError.value = ''
  try {
    const params = new URLSearchParams({ page: nextPage, page_size: pageSize })
    if (status.value !== '') params.set('status', status.value)
    let result = await api('/reports?' + params)
    const lastPage = Math.max(1, Math.ceil(result.total / pageSize))
    if (nextPage > lastPage) {
      params.set('page', lastPage)
      result = await api('/reports?' + params)
    }
    reports.value = result.items
    total.value = result.total
    page.value = result.page
  } catch (cause) {
    reports.value = []
    total.value = 0
    loadError.value = cause.message
  } finally {
    loading.value = false
  }
}

function changeFilter() {
  notice.value = ''
  actionError.value = ''
  load()
}

async function handle() {
  if (!pending.value || saving.value) return
  const { report, result } = pending.value
  pending.value = null
  notice.value = ''
  actionError.value = ''
  saving.value = true
  try {
    await api(`/reports/${report.id}/handle`, { method: 'POST', body: { status: result } })
    notice.value = `举报 #${report.id}${statuses[result]}`
  } catch (cause) {
    actionError.value = cause.message
  } finally {
    await load(page.value)
    saving.value = false
  }
}

onMounted(() => load())
</script>

<template>
  <section class="panel admin-reports" aria-labelledby="admin-reports-title">
    <header class="section-heading">
      <h2 id="admin-reports-title">举报管理</h2>
      <button type="button" :disabled="loading || saving" @click="load(page)">刷新举报</button>
    </header>
    <label class="report-filter">
      举报状态
      <select v-model="status" :disabled="loading || saving" @change="changeFilter">
        <option value="">全部状态</option>
        <option v-for="(label, value) in statuses" :key="value" :value="value">{{ label }}</option>
      </select>
    </label>
    <p v-if="notice" class="success" role="status">{{ notice }}</p>
    <p v-if="actionError" class="error" role="alert">{{ actionError }}</p>
    <p v-if="loading" class="muted" role="status">正在读取举报…</p>
    <p v-else-if="loadError" class="error" role="alert">{{ loadError }}</p>
    <div v-else-if="reports.length" class="table-scroll" tabindex="0" role="region" aria-label="举报列表">
      <table class="data-table">
        <thead>
          <tr>
            <th scope="col">举报对象</th><th scope="col">举报人</th><th scope="col">理由与说明</th>
            <th scope="col">举报时间</th><th scope="col">状态</th><th scope="col">处理</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="report in reports" :key="report.id">
            <td>
              <RouterLink v-if="report.target_type === 'product'" :to="`/products/${report.target_id}`">
                {{ report.target_name || '查看商品' }}
              </RouterLink>
              <span v-else>{{ report.target_name || '用户' }}</span>
              <div class="muted">{{ report.target_type === 'product' ? '商品' : '用户' }} #{{ report.target_id }}</div>
            </td>
            <td>{{ report.reporter_nickname }}</td>
            <td class="report-content">
              <strong>{{ report.reason }}</strong>
              <div v-if="report.detail" class="muted report-detail">{{ report.detail }}</div>
            </td>
            <td>{{ date(report.created_at) }}</td>
            <td>{{ statuses[report.status] }}</td>
            <td>
              <div v-if="report.status === 0" class="report-actions">
                <button type="button" :disabled="saving" @click="pending = { report, result: 1 }">标记已处理</button>
                <button type="button" :disabled="saving" @click="pending = { report, result: 2 }">驳回</button>
              </div>
              <template v-else>
                <div v-if="report.handled_by != null">管理员 #{{ report.handled_by }}</div>
                <div v-if="report.handled_at" class="muted">{{ date(report.handled_at) }}</div>
              </template>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-else class="muted">没有符合条件的举报</p>
    <div v-if="total > pageSize && !loading" class="pagination">
      <button type="button" :disabled="page <= 1 || saving" @click="load(page - 1)">上一页</button>
      <span>{{ page }} / {{ Math.ceil(total / pageSize) }}</span>
      <button type="button" :disabled="page * pageSize >= total || saving" @click="load(page + 1)">下一页</button>
    </div>
    <ConfirmDialog
      v-if="pending"
      :title="pending.result === 1 ? '将举报标记为已处理？' : '驳回这条举报？'"
      :description="`举报 #${pending.report.id} · ${pending.report.reason}`"
      :confirm-label="pending.result === 1 ? '标记已处理' : '确认驳回'"
      @cancel="pending = null"
      @confirm="handle"
    />
  </section>
</template>

<style scoped>
.admin-reports { margin-top: 20px; }
.admin-reports header, .admin-reports h2 { margin-top: 0; }
.report-filter { max-width: 200px; }
.report-content { min-width: 165px; max-width: 310px; overflow-wrap: anywhere; }
.report-detail { white-space: pre-wrap; }
.report-actions { display: flex; flex-wrap: wrap; gap: 6px; min-width: 116px; }
</style>
