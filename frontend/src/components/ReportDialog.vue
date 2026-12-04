<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../api'

const props = defineProps({
  target: { type: Object, required: true },
})
const emit = defineEmits(['cancel', 'submitted'])
const dialog = ref(null)
const reason = ref('')
const detail = ref('')
const error = ref('')
const saving = ref(false)

onMounted(() => dialog.value.showModal())

function cancel() {
  if (!saving.value) emit('cancel')
}

async function submit() {
  if (!reason.value.trim() || saving.value) return
  error.value = ''
  saving.value = true
  try {
    await api('/reports', {
      method: 'POST',
      body: {
        target_type: props.target.type,
        target_id: props.target.id,
        reason: reason.value.trim(),
        detail: detail.value.trim() || null,
      },
    })
    emit('submitted')
  } catch (cause) {
    error.value = cause.message
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <dialog ref="dialog" class="report-dialog" aria-labelledby="report-title" @cancel.prevent="cancel">
    <form @submit.prevent="submit">
      <h2 id="report-title">{{ target.type === 'product' ? '举报商品' : '举报卖家' }}</h2>
      <p class="muted report-target">{{ target.name }}</p>
      <label>
        举报理由
        <input v-model="reason" maxlength="50" required :disabled="saving" autofocus>
      </label>
      <label>
        补充说明（选填）
        <textarea v-model="detail" maxlength="255" rows="3" :disabled="saving"></textarea>
      </label>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <div class="actions">
        <button type="button" :disabled="saving" @click="cancel">取消</button>
        <button class="primary" type="submit" :disabled="saving || !reason.trim()">
          {{ saving ? '提交中…' : '提交举报' }}
        </button>
      </div>
    </form>
  </dialog>
</template>

<style scoped>
.report-dialog {
  width: min(480px, calc(100% - 32px));
  max-width: none;
  max-height: calc(100dvh - 32px);
  padding: 24px;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: #fff;
  color: #24324b;
  box-shadow: 0 16px 48px #23396c30;
}
.report-dialog::backdrop { background: #23345738; }
.report-dialog h2 { margin: 0; }
.report-target { overflow-wrap: anywhere; }
.actions { justify-content: flex-end; }
</style>
