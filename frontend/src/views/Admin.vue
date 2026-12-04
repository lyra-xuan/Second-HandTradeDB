<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api, auth } from '../api'
import { date, money } from '../domain'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import AdminReports from '../components/AdminReports.vue'

const router = useRouter()
const keyword = ref('')
const activeKeyword = ref('')
const users = ref([])
const userPage = ref(1)
const userTotal = ref(0)
const usersLoading = ref(false)
const userError = ref('')
const productId = ref(null)
const productKeyword = ref('')
const productResults = ref(null)
const productLoading = ref(false)
const productError = ref('')
const productPageSize = 10
const pending = ref(null)
const saving = ref(false)
const statusError = ref('')
const notice = ref('')
const logs = ref([])
const page = ref(1)
const total = ref(0)
const pageSize = 20
const loading = ref(false)
const logError = ref('')
const actions = { auto_user_status: '用户状态变更（自动审计）' }

async function loadLogs(nextPage) {
  if (loading.value) return
  loading.value = true
  logError.value = ''
  try {
    const result = await api('/admin/logs?page=' + nextPage + '&page_size=' + pageSize)
    logs.value = result.items
    total.value = result.total
    page.value = result.page
  } catch (error) {
    logError.value = error.message
  } finally {
    loading.value = false
  }
}

async function loadUsers(nextPage = 1, search = activeKeyword.value) {
  if (usersLoading.value) return
  usersLoading.value = true
  userError.value = ''
  try {
    const params = new URLSearchParams({ page: nextPage, page_size: pageSize })
    if (search) params.set('keyword', search)
    const result = await api('/admin/users?' + params)
    users.value = result.items
    userTotal.value = result.total
    userPage.value = result.page
    activeKeyword.value = search
  } catch (error) {
    userError.value = error.message
  } finally {
    usersLoading.value = false
  }
}

function requestChange(user) {
  if (saving.value || usersLoading.value || user.id === auth.user?.id) return
  notice.value = ''
  statusError.value = ''
  pending.value = {
    id: user.id,
    studentNo: user.student_no,
    nickname: user.nickname,
    status: user.status === 0 ? 1 : 0,
  }
}

async function changeStatus() {
  const change = pending.value
  pending.value = null
  if (!change || saving.value) return
  saving.value = true
  try {
    await api('/admin/users/' + change.id + '/status', {
      method: 'PATCH',
      body: { status: change.status },
    })
    users.value = users.value.map(user => user.id === change.id ? { ...user, status: change.status } : user)
    notice.value = change.nickname + (change.status === 0 ? ' 已封禁' : ' 已解封')
    await loadLogs(1)
  } catch (error) {
    statusError.value = error.message
  } finally {
    saving.value = false
  }
}

function openProduct() {
  if (Number.isSafeInteger(productId.value) && productId.value > 0) {
    router.push('/products/' + productId.value)
  }
}

async function searchProducts(search, nextPage = 1) {
  if (!search || productLoading.value) return
  productLoading.value = true
  productError.value = ''
  try {
    const params = new URLSearchParams({ keyword: search, page: nextPage, page_size: productPageSize })
    const result = await api('/products?' + params)
    productResults.value = { ...result, keyword: search }
  } catch (error) {
    productError.value = error.message
  } finally {
    productLoading.value = false
  }
}

onMounted(() => {
  loadUsers()
  loadLogs(1)
})
</script>

<template>
  <header class="section-heading"><h1>管理中心</h1></header>
  <section class="panel">
    <h2>用户管理</h2>
    <form class="user-search" @submit.prevent="loadUsers(1, keyword)">
      <label for="managed-user-search">学号或昵称</label>
      <input id="managed-user-search" v-model.trim="keyword" type="search" maxlength="50" :disabled="saving">
      <button type="submit" class="primary" :disabled="usersLoading || saving">搜索</button>
      <button type="button" :disabled="usersLoading || saving" @click="keyword = ''; loadUsers(1, '')">显示全部</button>
    </form>
    <p v-if="statusError" class="error" role="alert">{{ statusError }}</p>
    <p v-if="notice" class="success" role="status">{{ notice }}</p>
    <p v-if="usersLoading" class="muted" role="status">正在查询用户…</p>
    <p v-else-if="userError" class="error" role="alert">{{ userError }}</p>
    <div v-else-if="users.length" class="table-scroll user-list-scroll" role="region" aria-label="用户列表" tabindex="0">
      <table class="data-table">
        <thead>
          <tr><th scope="col">学号</th><th scope="col">昵称</th><th scope="col">身份</th><th scope="col">状态</th><th scope="col">操作</th></tr>
        </thead>
        <tbody>
          <tr v-for="user in users" :key="user.id">
            <td>{{ user.student_no }}</td><td>{{ user.nickname }}</td>
            <td>{{ user.is_admin ? '管理员' : '普通用户' }}</td>
            <td>{{ user.status === 0 ? '已封禁' : '正常' }}</td>
            <td>
              <span v-if="user.id === auth.user?.id">当前账号</span>
              <button v-else type="button" :disabled="saving || loading" @click="requestChange(user)">
                {{ user.status === 0 ? '解封' : '封禁' }}
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-else class="muted">没有找到匹配的用户</p>
    <div v-if="userTotal > pageSize && !userError" class="pagination">
      <button type="button" :disabled="userPage <= 1 || usersLoading || saving" @click="loadUsers(userPage - 1)">上一页</button>
      <span>{{ userPage }} / {{ Math.ceil(userTotal / pageSize) }}</span>
      <button type="button" :disabled="userPage * pageSize >= userTotal || usersLoading || saving" @click="loadUsers(userPage + 1)">下一页</button>
    </div>
  </section>

  <section class="panel admin-product">
    <h2>商品管理</h2>
    <form class="admin-search" @submit.prevent="searchProducts(productKeyword)">
      <label for="managed-product-search">商品名称</label>
      <input id="managed-product-search" v-model.trim="productKeyword" type="search" maxlength="50" placeholder="输入在售商品名称">
      <button type="submit" class="primary" :disabled="!productKeyword || productLoading">搜索在售商品</button>
    </form>
    <p v-if="productLoading" class="muted" role="status">正在搜索商品…</p>
    <p v-else-if="productError" class="error" role="alert">{{ productError }}</p>
    <template v-else-if="productResults">
      <p v-if="!productResults.items.length" class="muted" role="status">没有找到匹配的在售商品</p>
      <div v-else class="table-scroll">
        <table class="data-table" aria-label="在售商品搜索结果">
          <thead><tr><th scope="col">商品 ID</th><th scope="col">商品名称</th><th scope="col">分类</th><th scope="col">价格</th></tr></thead>
          <tbody>
            <tr v-for="product in productResults.items" :key="product.id">
              <td>{{ product.id }}</td>
              <td><RouterLink :to="'/products/' + product.id">{{ product.title }}</RouterLink></td>
              <td>{{ product.category_name }}</td>
              <td>¥ {{ money(product.price) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-if="productResults.total > productPageSize" class="pagination">
        <button type="button" :disabled="productResults.page <= 1" @click="searchProducts(productResults.keyword, productResults.page - 1)">上一页</button>
        <span>{{ productResults.page }} / {{ Math.ceil(productResults.total / productPageSize) }}</span>
        <button type="button" :disabled="productResults.page * productPageSize >= productResults.total" @click="searchProducts(productResults.keyword, productResults.page + 1)">下一页</button>
      </div>
    </template>
    <form class="admin-search product-id-search" @submit.prevent="openProduct">
      <label for="managed-product-id">商品 ID</label>
      <input id="managed-product-id" v-model.number="productId" type="number" min="1" max="9007199254740991" step="1" placeholder="见搜索结果或商品详情" required>
      <button type="submit">打开商品详情</button>
    </form>
  </section>

  <AdminReports />

  <section class="panel admin-logs">
    <header class="section-heading">
      <h2>操作日志</h2>
      <button type="button" :disabled="loading || saving" @click="loadLogs(page)">刷新日志</button>
    </header>
    <p v-if="loading" class="muted" role="status">正在读取日志…</p>
    <p v-if="logError" class="error" role="alert">{{ logError }}</p>
    <div v-if="logs.length" class="table-scroll">
      <table class="data-table">
        <thead><tr><th scope="col">时间</th><th scope="col">操作</th><th scope="col">操作者</th><th scope="col">目标</th><th scope="col">详情</th></tr></thead>
        <tbody>
          <tr v-for="log in logs" :key="log.id">
            <td>{{ date(log.created_at) }}</td>
            <td>{{ actions[log.action] || log.action }}</td>
            <td>{{ log.admin_id == null ? '系统' : '#' + log.admin_id }}</td>
            <td>{{ log.target_type === 'user' ? '用户' : log.target_type }} #{{ log.target_id }}</td>
            <td>{{ log.detail || '—' }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-else-if="!loading && !logError" class="muted">暂无操作日志</p>
    <div v-if="total > pageSize" class="pagination">
      <button type="button" :disabled="page <= 1 || loading || saving" @click="loadLogs(page - 1)">上一页</button>
      <span>{{ page }} / {{ Math.ceil(total / pageSize) }}</span>
      <button type="button" :disabled="page * pageSize >= total || loading || saving" @click="loadLogs(page + 1)">下一页</button>
    </div>
  </section>

  <ConfirmDialog
    v-if="pending"
    :title="(pending.status === 0 ? '封禁' : '解封') + pending.nickname + '？'"
    :description="'学号 ' + pending.studentNo"
    :confirm-label="pending.status === 0 ? '确认封禁' : '确认解封'"
    @cancel="pending = null"
    @confirm="changeStatus"
  />
</template>

<style scoped>
.user-search, .admin-search { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin-bottom: 16px; }
:is(.user-search, .admin-search) label { margin: 0; }
:is(.user-search, .admin-search) input { min-width: 160px; flex: 1; }
.user-list-scroll {
  max-height: clamp(230px, 42vh, 360px);
  overflow: auto;
}
.user-list-scroll:focus-visible { outline: 2px solid var(--primary); border-radius: 4px; }
.user-list-scroll thead th { position: sticky; top: 0; z-index: 1; }
.product-id-search { margin: 16px 0 0; padding-top: 16px; border-top: 1px solid var(--line); }
@media (max-width: 600px) {
  :is(.user-search, .admin-search) label { flex-basis: 100%; }
}
.admin-logs, .admin-product { margin-top: 20px; }
.admin-logs header { margin-top: 0; }
.admin-logs h2 { margin: 0; }
</style>
