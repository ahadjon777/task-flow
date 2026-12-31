<script setup>
import { onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from './stores/auth'
import api from './services/api'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const unreadCount = ref(0)
let refreshTimer
let reconnectTimer
let notificationSocket

async function loadUnreadCount() {
  if (!auth.isAuthenticated) { unreadCount.value = 0; return }
  try {
    const { data } = await api.get('/notifications/')
    unreadCount.value = data.unread_count
  } catch { /* Keep navigation usable if the API is temporarily unavailable. */ }
}

function disconnectNotificationSocket() {
  if (reconnectTimer) window.clearTimeout(reconnectTimer)
  reconnectTimer = undefined
  if (notificationSocket) {
    notificationSocket.onclose = null
    notificationSocket.close()
    notificationSocket = undefined
  }
}

function connectNotificationSocket() {
  disconnectNotificationSocket()
  if (!auth.isAuthenticated) return
  const token = localStorage.getItem('taskflow_access')
  if (!token) return

  const base = new URL(api.defaults.baseURL)
  base.protocol = base.protocol === 'https:' ? 'wss:' : 'ws:'
  const apiPath = base.pathname.endsWith('/api/') ? base.pathname.slice(0, -5) : base.pathname.endsWith('/api') ? base.pathname.slice(0, -4) : base.pathname
  base.pathname = apiPath.replace(/\/$/, '') + '/ws/notifications/'
  base.search = ''
  base.hash = ''

  try {
    notificationSocket = new WebSocket(base.toString(), ['taskflow', token])
    notificationSocket.onmessage = (event) => {
      try {
        const notification = JSON.parse(event.data)
        if (notification.id) {
          unreadCount.value += 1
          if (route.path === '/notifications') loadUnreadCount()
        }
      } catch { /* Ignore malformed socket payloads. */ }
    }
    notificationSocket.onclose = () => {
      if (auth.isAuthenticated) reconnectTimer = window.setTimeout(connectNotificationSocket, 5000)
    }
    notificationSocket.onerror = () => notificationSocket?.close()
  } catch {
    reconnectTimer = window.setTimeout(connectNotificationSocket, 5000)
  }
}

function logout() {
  disconnectNotificationSocket()
  auth.logout()
  unreadCount.value = 0
  router.push('/login')
}
watch(() => auth.isAuthenticated, (authenticated) => {
  if (authenticated) {
    loadUnreadCount()
    connectNotificationSocket()
  } else {
    disconnectNotificationSocket()
    unreadCount.value = 0
  }
})
onMounted(() => {
  loadUnreadCount()
  connectNotificationSocket()
  refreshTimer = window.setInterval(loadUnreadCount, 60000)
})
onUnmounted(() => {
  window.clearInterval(refreshTimer)
  disconnectNotificationSocket()
})
watch(() => route.path, () => loadUnreadCount())
</script>

<template>
  <div class="app-shell">
    <header v-if="auth.isAuthenticated && route.path !== '/login'" class="topbar">
      <router-link to="/" class="brand"><span class="brand-mark">T</span><span>TaskFlow</span></router-link>
      <nav class="main-nav">
        <router-link to="/" exact-active-class="active">Topshiriqlar</router-link>
        <router-link to="/reports" active-class="active">Hisobotlar</router-link>
        <router-link to="/notifications" active-class="active" class="notification-nav">Bildirishnomalar <span v-if="unreadCount" class="nav-count">{{ unreadCount > 99 ? '99+' : unreadCount }}</span></router-link>
      </nav>
      <div class="topbar-right">
        <div class="user-chip">
          <span class="avatar">{{ (auth.user?.full_name || auth.user?.username || 'U').slice(0, 1).toUpperCase() }}</span>
          <span class="user-meta"><strong>{{ auth.user?.full_name || auth.user?.username }}</strong><small>{{ auth.user?.position || auth.user?.role }}</small></span>
        </div>
        <Button icon="pi pi-sign-out" severity="secondary" text rounded aria-label="Chiqish" @click="logout" />
      </div>
    </header>
    <main :class="{ 'main-content': auth.isAuthenticated && route.path !== '/login' }">
      <router-view />
    </main>
    <Toast />
  </div>
</template>
