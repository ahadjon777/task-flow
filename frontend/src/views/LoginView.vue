<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { configureApiBaseUrl } from '../services/api'

const username = ref('')
const password = ref('')
const serverUrl = ref(localStorage.getItem('taskflow_api_url') || import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api')
const loading = ref(false)
const error = ref('')
const router = useRouter()
const auth = useAuthStore()

async function submit() {
  error.value = ''
  loading.value = true
  try {
    configureApiBaseUrl(serverUrl.value)
    await auth.login(username.value, password.value)
    router.push('/')
  } catch (e) {
    error.value = e.response?.data?.detail || 'Login yoki parol noto‘g‘ri. Qayta urinib ko‘ring.'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-page">
    <section class="login-aside">
      <div class="login-brand"><span class="brand-mark large">T</span><span>TaskFlow</span></div>
      <div class="login-message">
        <div class="eyebrow">ISH JARAYONINI BOSHQARISH</div>
        <h1>Topshiriqlar.<br />Aniq nazorat.<br /><em>Natija.</em></h1>
        <p>Jamoa vazifalarini bir joyda boshqaring, muddatlarni kuzating va bajarilgan ishlarni tasdiqlang.</p>
      </div>
      <div class="login-foot">Ichki korporativ tizim · Lokal tarmoq</div>
    </section>
    <section class="login-form-side">
      <form class="login-card" @submit.prevent="submit">
        <div class="eyebrow">XUSH KELIBSIZ</div>
        <h2>Tizimga kirish</h2>
        <p class="muted">Davom etish uchun login va parolingizni kiriting.</p>
        <label for="serverUrl">Server manzili</label>
        <InputText id="serverUrl" v-model="serverUrl" class="w-full" placeholder="http://192.168.1.10:8000/api" required />
        <small class="muted">Tashkilot serverining LAN manzili. Shu kompyuterda server bo‘lsa localhost qoldiring.</small>
        <label for="username">Login</label>
        <InputText id="username" v-model="username" autocomplete="username" placeholder="Login" class="w-full" required />
        <label for="password">Parol</label>
        <Password id="password" v-model="password" :feedback="false" toggle-mask input-class="w-full" class="w-full" placeholder="Parol" autocomplete="current-password" required />
        <Message v-if="error" severity="error" :closable="false">{{ error }}</Message>
        <Button type="submit" label="Kirish" icon="pi pi-arrow-right" icon-pos="right" :loading="loading" class="w-full login-button" />
        <small class="muted security-note"><i class="pi pi-lock"></i> Himoyalangan korporativ kirish</small>
      </form>
    </section>
  </div>
</template>