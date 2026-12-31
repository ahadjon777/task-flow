<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '../services/api'

const router = useRouter()
const loading = ref(false)
const error = ref('')
const items = ref([])
const unreadCount = ref(0)

async function loadNotifications() {
  loading.value = true
  error.value = ''
  try {
    const { data } = await api.get('/notifications/')
    items.value = data.results
    unreadCount.value = data.unread_count
  } catch (err) {
    error.value = err.response?.data?.detail || 'Bildirishnomalarni yuklashda xatolik.'
  } finally {
    loading.value = false
  }
}

async function markRead(item) {
  if (!item.read_at) {
    try {
      await api.post(`/notifications/${item.id}/read/`)
      item.read_at = new Date().toISOString()
      unreadCount.value = Math.max(0, unreadCount.value - 1)
    } catch {
      error.value = 'Bildirishnomani o‘qilgan deb belgilab bo‘lmadi.'
      return
    }
  }
  if (item.task) router.push(`/tasks/${item.task}`)
}

async function markAllRead() {
  try {
    await api.post('/notifications/read-all/')
    const now = new Date().toISOString()
    items.value.forEach(item => { if (!item.read_at) item.read_at = now })
    unreadCount.value = 0
  } catch {
    error.value = 'Bildirishnomalarni yangilashda xatolik.'
  }
}

onMounted(loadNotifications)
</script>

<template>
  <section class="page-container">
    <div class="page-heading">
      <div><p class="eyebrow">XABARLAR</p><h1>Bildirishnomalar</h1><p class="muted">Topshiriqlar bo‘yicha so‘nggi yangiliklar.</p></div>
      <div class="notification-actions">
        <Button label="Yangilash" icon="pi pi-refresh" severity="secondary" outlined :loading="loading" @click="loadNotifications" />
        <Button label="Barchasini o‘qilgan qilish" icon="pi pi-check-double" :disabled="unreadCount===0" @click="markAllRead" />
      </div>
    </div>
    <Message v-if="error" severity="error">{{ error }}</Message>
    <div class="notification-summary">{{ unreadCount }} ta o‘qilmagan bildirishnoma</div>
    <div v-if="loading && !items.length" class="loading-state">Yuklanmoqda...</div>
    <div v-else-if="!items.length" class="empty-notifications"><i class="pi pi-inbox"></i><strong>Hozircha bildirishnomalar yo‘q</strong><span>Yangi topshiriq yoki holat o‘zgarishi haqida xabarlar shu yerda ko‘rinadi.</span></div>
    <div v-else class="notification-list">
      <button v-for="item in items" :key="item.id" class="notification-item" :class="{ unread: !item.read_at }" @click="markRead(item)">
        <span class="notification-icon"><i class="pi pi-bell"></i></span>
        <span class="notification-body"><strong>{{ item.title }}</strong><span>{{ item.message }}</span><small>{{ new Date(item.created_at).toLocaleString('uz-UZ') }}<template v-if="item.task_title"> · {{ item.task_title }}</template></small></span>
        <span v-if="!item.read_at" class="unread-dot"></span>
      </button>
    </div>
  </section>
</template>
