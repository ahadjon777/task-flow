<script setup>
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from './stores/auth'
const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
function logout() {
  auth.logout()
  router.push('/login')
}
</script>

<template>
  <div class="app-shell">
    <header v-if="auth.isAuthenticated && route.path !== '/login'" class="topbar">
      <router-link to="/" class="brand"><span class="brand-mark">T</span><span>TaskFlow</span></router-link>
      <nav class="main-nav">
        <router-link to="/" exact-active-class="active">Topshiriqlar</router-link>
        <router-link to="/reports" active-class="active">Hisobotlar</router-link>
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
