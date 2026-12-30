<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useToast } from 'primevue/usetoast'
import api from '../services/api'
import { useAuthStore } from '../stores/auth'

const route = useRoute()
const router = useRouter()
const toast = useToast()
const auth = useAuthStore()
const task = ref(null)
const files = ref([])
const extensions = ref([])
const loading = ref(true)
const actionLoading = ref(false)
const comment = ref('')
const progress = ref(30)
const reviewDecision = ref('approved')
const reviewComment = ref('')
const extensionDate = ref('')
const extensionReason = ref('')
const selectedFile = ref(null)

const statusLabels = { assigned: 'Biriktirilgan', in_progress: 'Jarayonda', awaiting_review: 'Tekshiruvda', returned: 'Qayta ishlash', approved: 'Tasdiqlangan', cancelled: 'Bekor qilingan' }
const priorityLabels = { low: 'Past', normal: 'Oddiy', high: 'Yuqori', urgent: 'Shoshilinch' }
const myAssignment = () => task.value?.assignees?.find(a => a.user === auth.user?.id)
const canReview = () => task.value && (task.value.creator === auth.user?.id || auth.isAdmin) && task.value.status === 'awaiting_review'
const canWork = () => ['assigned','accepted','in_progress','returned'].includes(myAssignment()?.status)
function date(value) { return value ? new Date(value).toLocaleString('uz-UZ') : '—' }
function errorText(e) { return e.response?.data?.detail || Object.values(e.response?.data || {}).flat().join(' ') || 'Amalni bajarib bo‘lmadi.' }
async function load() {
  loading.value = true
  try {
    const { data } = await api.get(`/tasks/${route.params.id}/`)
    task.value = data
    progress.value = myAssignment()?.progress || 0
    const [f, d] = await Promise.all([
      api.get(`/tasks/${route.params.id}/attachments/`).catch(() => ({ data: [] })),
      api.get(`/tasks/${route.params.id}/deadline-requests/`).catch(() => ({ data: [] })),
    ])
    files.value = f.data
    extensions.value = d.data
  } catch (e) { toast.add({ severity: 'error', summary: 'Xatolik', detail: errorText(e), life: 4000 }) }
  finally { loading.value = false }
}
async function action(name, payload = {}) {
  actionLoading.value = true
  try {
    await api.post(`/tasks/${route.params.id}/${name}/`, payload)
    toast.add({ severity: 'success', summary: 'Bajarildi', detail: 'Topshiriq holati yangilandi.', life: 2500 })
    await load()
  } catch (e) { toast.add({ severity: 'error', summary: 'Xatolik', detail: errorText(e), life: 5000 }) }
  finally { actionLoading.value = false }
}
async function upload() {
  if (!selectedFile.value) return
  const body = new FormData()
  body.append('file', selectedFile.value)
  try {
    await api.post(`/tasks/${route.params.id}/attachments/`, body)
    selectedFile.value = null
    await load()
    toast.add({ severity: 'success', summary: 'Fayl biriktirildi', life: 2500 })
  } catch (e) { toast.add({ severity: 'error', summary: 'Xatolik', detail: errorText(e), life: 4000 }) }
}
async function download(file) {
  try {
    const { data } = await api.get(file.download_url, { responseType: 'blob' })
    const url = URL.createObjectURL(data)
    const link = document.createElement('a')
    link.href = url
    link.download = file.original_name
    link.click()
    URL.revokeObjectURL(url)
  } catch (e) { toast.add({ severity: 'error', summary: 'Yuklab bo‘lmadi', detail: errorText(e), life: 4000 }) }
}
async function requestExtension() {
  await action('deadline-requests', { requested_due_at: new Date(extensionDate.value).toISOString(), reason: extensionReason.value })
  extensionDate.value = ''
  extensionReason.value = ''
}
async function reviewExtension(item, decision) {
  await action('review-deadline', { request_id: item.id, decision })
}
onMounted(load)
</script>

<template>
  <div class="page-wrap" v-if="!loading || task">
    <div class="back-row"><Button label="Orqaga" icon="pi pi-arrow-left" text severity="secondary" @click="router.push('/')" /></div>
    <div v-if="task" class="detail-heading">
      <div><div class="eyebrow">TOPSHIRIQ #{{ task.id }}</div><h1>{{ task.title }}</h1><div class="tag-row"><Tag :value="statusLabels[task.status] || task.status" /><Tag :value="priorityLabels[task.priority] || task.priority" severity="secondary" /><Tag v-if="task.is_overdue" value="Muddati o‘tgan" severity="danger" /></div></div>
    </div>
    <div v-if="task" class="detail-grid">
      <div class="detail-main">
        <section class="content-card detail-card"><h3>Topshiriq tafsilotlari</h3><p class="description-text">{{ task.description || 'Tavsif kiritilmagan.' }}</p><div class="meta-grid"><div><span>Topshiriq beruvchi</span><strong>{{ task.creator_name }}</strong></div><div><span>Bajarish muddati</span><strong>{{ date(task.due_at) }}</strong></div><div><span>Yaratilgan</span><strong>{{ date(task.created_at) }}</strong></div></div></section>
        <section class="content-card detail-card"><h3>Ijrochilar</h3><div v-for="person in task.assignees" :key="person.id" class="assignee-row"><div class="avatar">{{ (person.user_name || person.user_username || '?').slice(0,1) }}</div><div class="assignee-info"><strong>{{ person.user_name || person.user_username }}</strong><small>{{ person.user_username }}</small><ProgressBar :value="person.progress" :show-value="false" /></div><div class="assignee-progress">{{ person.progress }}%</div></div></section>
        <section class="content-card detail-card"><div class="section-heading"><h3>Fayllar</h3><span class="muted small">{{ files.length }} ta fayl</span></div><div v-for="file in files" :key="file.id" class="file-row"><i class="pi pi-file"></i><span>{{ file.original_name }}</span><Button icon="pi pi-download" text rounded @click="download(file)" /></div><div class="upload-row"><input type="file" @change="selectedFile = $event.target.files[0]" /><Button label="Biriktirish" icon="pi pi-upload" size="small" :disabled="!selectedFile" @click="upload" /></div></section>
        <section class="content-card detail-card"><h3>Topshiriq tarixi</h3><div v-for="entry in task.history" :key="entry.id" class="history-row"><span class="history-dot"></span><div><strong>{{ entry.event.replaceAll('_',' ') }}</strong><small>{{ entry.actor_name }} · {{ date(entry.created_at) }}</small><p v-if="entry.comment">{{ entry.comment }}</p></div></div></section>
      </div>
      <aside class="detail-side">
        <section v-if="myAssignment() && canWork()" class="content-card action-card"><h3>Mening harakatlarim</h3><Button v-if="myAssignment().status === 'assigned'" label="Topshiriqni qabul qilish" icon="pi pi-check" class="w-full" :loading="actionLoading" @click="action('accept')" /><Button v-if="['accepted','returned'].includes(myAssignment().status)" label="Ishni boshlash" icon="pi pi-play" class="w-full" :loading="actionLoading" @click="action('start')" /><template v-if="['accepted','in_progress','returned'].includes(myAssignment().status)"><label>Bajarilish: {{ progress }}%</label><Slider v-model="progress" :min="1" :max="99" /><Button label="Jarayonni saqlash" severity="secondary" outlined class="w-full" :loading="actionLoading" @click="action('progress', { progress, comment })" /><Textarea v-model="comment" placeholder="Izoh (ixtiyoriy)" rows="2" class="w-full" /><Button label="Tekshiruvga yuborish" icon="pi pi-send" class="w-full" :loading="actionLoading" @click="action('submit', { comment })" /></template></section>
        <section v-if="canReview()" class="content-card action-card"><h3>Tekshiruv</h3><label>Qaror</label><Select v-model="reviewDecision" :options="[{label:'Tasdiqlash',value:'approved'},{label:'Qayta ishlashga qaytarish',value:'returned'}]" option-label="label" option-value="value" class="w-full" /><Textarea v-model="reviewComment" rows="3" placeholder="Izoh yoki qaytarish sababi" class="w-full" /><Button :label="reviewDecision === 'approved' ? 'Tasdiqlash' : 'Qaytarish'" :severity="reviewDecision === 'approved' ? 'success' : 'danger'" class="w-full" :loading="actionLoading" @click="action('review', { decision: reviewDecision, comment: reviewComment })" /></section>
        <section v-if="myAssignment() && !['approved','cancelled'].includes(task.status)" class="content-card action-card"><h3>Muddatni uzaytirish</h3><label>Yangi muddat</label><input v-model="extensionDate" type="datetime-local" class="native-input" /><label>Sabab</label><Textarea v-model="extensionReason" rows="3" class="w-full" placeholder="Sababini yozing" /><Button label="So‘rov yuborish" icon="pi pi-clock" severity="secondary" outlined class="w-full" :disabled="!extensionDate || !extensionReason.trim()" @click="requestExtension" /></section>
        <section class="content-card action-card"><h3>Muddat so‘rovlari</h3><div v-for="item in extensions" :key="item.id" class="extension-item"><strong>{{ date(item.requested_due_at) }}</strong><Tag :value="item.status" severity="secondary" /><small>{{ item.reason }}</small><div v-if="item.status === 'pending' && (task.creator === auth.user?.id || auth.isAdmin)" class="inline-actions"><Button label="Qabul" size="small" severity="success" text @click="reviewExtension(item,'approved')" /><Button label="Rad etish" size="small" severity="danger" text @click="reviewExtension(item,'rejected')" /></div></div><p v-if="!extensions.length" class="muted small">So‘rovlar yo‘q.</p></section>
      </aside>
    </div>
    <ProgressSpinner v-else />
  </div>
</template>