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

async function loadUnreadCount() {
  if (!auth.isAuthenticated) { unreadCount.value = 0; return }
  try {
    const { data } = await api.get('/notifications/')
    unreadCount.value = data.unread_count
  } catch { /* Keep navigation usable if the API is temporarily unavailable. */ }
}
function logout() {
  auth.logout()
  unreadCount.value = 0
  router.push('/login')
}
watch(() => auth.isAuthenticated, loadUnreadCount)
onMounted(() => {
  loadUnreadCount()
  refreshTimer = window.setInterval(loadUnreadCount, 60000)
})
onUnmounted(() => window.clearInterval(refreshTimer))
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
