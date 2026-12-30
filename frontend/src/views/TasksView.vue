<script setup>
import { computed, onMounted, ref } from 'vue'
import { useToast } from 'primevue/usetoast'
import api from '../services/api'
import { useAuthStore } from '../stores/auth'

const toast = useToast()
const auth = useAuthStore()
const tasks = ref([])
const users = ref([])
const loading = ref(true)
const showCreate = ref(false)
const saving = ref(false)
const search = ref('')
const filter = ref('all')
const form = ref({ title: '', description: '', priority: 'normal', starts_at: '', due_at: '', assignee_ids: [] })

const statusLabels = {
  assigned: 'Biriktirilgan', in_progress: 'Jarayonda', awaiting_review: 'Tekshiruvda',
  returned: 'Qayta ishlash', approved: 'Tasdiqlangan', cancelled: 'Bekor qilingan',
}
const priorityLabels = { low: 'Past', normal: 'Oddiy', high: 'Yuqori', urgent: 'Shoshilinch' }
const visibleTasks = computed(() => tasks.value.filter((task) => {
  const matchesSearch = `${task.title} ${task.creator_name}`.toLowerCase().includes(search.value.toLowerCase())
  const matchesFilter = filter.value === 'all' || task.status === filter.value
  return matchesSearch && matchesFilter
}))
const stats = computed(() => [
  { label: 'Jami topshiriqlar', value: tasks.value.length, icon: 'pi pi-list', tone: 'blue' },
  { label: 'Jarayonda', value: tasks.value.filter(t => t.status === 'in_progress').length, icon: 'pi pi-sync', tone: 'violet' },
  { label: 'Tekshiruvda', value: tasks.value.filter(t => t.status === 'awaiting_review').length, icon: 'pi pi-eye', tone: 'amber' },
  { label: 'Muddati o‘tgan', value: tasks.value.filter(t => t.is_overdue).length, icon: 'pi pi-clock', tone: 'red' },
])
function formatDate(value) {
  return value ? new Date(value).toLocaleString('uz-UZ', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' }) : '—'
}
function statusSeverity(status) {
  return ({ assigned: 'info', in_progress: 'warn', awaiting_review: 'contrast', returned: 'danger', approved: 'success', cancelled: 'secondary' })[status] || 'secondary'
}
async function load() {
  loading.value = true
  try {
    const [taskResponse, userResponse] = await Promise.all([
      api.get('/tasks/'),
      api.get('/users/').catch(() => ({ data: { results: [] } })),
    ])
    tasks.value = Array.isArray(taskResponse.data) ? taskResponse.data : taskResponse.data.results || []
    users.value = Array.isArray(userResponse.data) ? userResponse.data : userResponse.data.results || []
  } catch (e) {
    toast.add({ severity: 'error', summary: 'Xatolik', detail: e.response?.data?.detail || 'Topshiriqlarni yuklab bo‘lmadi.', life: 4000 })
  } finally { loading.value = false }
}
async function createTask() {
  saving.value = true
  try {
    await api.post('/tasks/', {
      ...form.value,
      starts_at: form.value.starts_at ? new Date(form.value.starts_at).toISOString() : null,
      due_at: new Date(form.value.due_at).toISOString(),
    })
    toast.add({ severity: 'success', summary: 'Saqlandi', detail: 'Topshiriq yaratildi.', life: 2500 })
    showCreate.value = false
    form.value = { title: '', description: '', priority: 'normal', starts_at: '', due_at: '', assignee_ids: [] }
    await load()
  } catch (e) {
    const data = e.response?.data
    toast.add({ severity: 'error', summary: 'Saqlanmadi', detail: data?.detail || Object.values(data || {}).flat().join(' ') || 'Ma’lumotlarni tekshiring.', life: 5000 })
  } finally { saving.value = false }
}
onMounted(load)
</script>

<template>
  <div class="page-wrap">
    <div class="page-heading">
      <div><div class="eyebrow">ISH PANELI</div><h1>Topshiriqlar</h1><p class="muted">Jamoa topshiriqlari va bajarilish holati</p></div>
      <div class="heading-actions">
        <Button icon="pi pi-refresh" severity="secondary" outlined aria-label="Yangilash" @click="load" />
        <Button v-if="['admin','leader','leader_assistant'].includes(auth.user?.role)" label="Yangi topshiriq" icon="pi pi-plus" @click="showCreate = true" />
      </div>
    </div>

    <div class="stats-grid">
      <div v-for="item in stats" :key="item.label" class="stat-card">
        <div><span class="stat-label">{{ item.label }}</span><strong class="stat-value">{{ item.value }}</strong></div>
        <span class="stat-icon" :class="item.tone"><i :class="item.icon"></i></span>
      </div>
    </div>

    <section class="content-card">
      <div class="list-toolbar">
        <div><h3>Barcha topshiriqlar</h3><p class="muted small">Sizga ko‘rinadigan topshiriqlar ro‘yxati</p></div>
        <div class="toolbar-controls">
          <IconField><InputIcon class="pi pi-search" /><InputText v-model="search" placeholder="Qidirish..." /></IconField>
          <Select v-model="filter" :options="[{label:'Barchasi',value:'all'}, ...Object.entries(statusLabels).map(([value,label])=>({label,value}))]" option-label="label" option-value="value" placeholder="Holat" />
        </div>
      </div>
      <DataTable :value="visibleTasks" :loading="loading" striped-rows paginator :rows="10" :rows-per-page-options="[10,20,50]" responsive-layout="scroll" class="task-table">
        <template #empty><div class="empty-state"><i class="pi pi-inbox"></i><strong>Hozircha topshiriqlar yo‘q</strong><span>Yangi topshiriq yaratilganda shu yerda ko‘rinadi.</span></div></template>
        <Column field="title" header="Topshiriq" :sortable="true">
          <template #body="{ data }"><router-link :to="`/tasks/${data.id}`" class="task-title-link">{{ data.title }}</router-link><small class="table-subtitle">{{ data.creator_name || '—' }}</small></template>
        </Column>
        <Column field="priority" header="Muhimlik">
          <template #body="{ data }"><Tag :value="priorityLabels[data.priority] || data.priority" :severity="data.priority === 'urgent' ? 'danger' : data.priority === 'high' ? 'warn' : 'secondary'" /></template>
        </Column>
        <Column field="status" header="Holat"><template #body="{ data }"><Tag :value="statusLabels[data.status] || data.status" :severity="statusSeverity(data.status)" /></template></Column>
        <Column field="due_at" header="Muddat" :sortable="true"><template #body="{ data }"><span :class="{ 'overdue-text': data.is_overdue }">{{ formatDate(data.due_at) }}</span></template></Column>
        <Column header="Ijrochilar"><template #body="{ data }">{{ data.assignees?.length || 0 }} nafar</template></Column>
        <Column header=""><template #body="{ data }"><router-link :to="`/tasks/${data.id}`" class="icon-link"><i class="pi pi-chevron-right"></i></router-link></template></Column>
      </DataTable>
    </section>

    <Dialog v-model:visible="showCreate" modal header="Yangi topshiriq" :style="{ width: 'min(620px, 94vw)' }">
      <form class="dialog-form" @submit.prevent="createTask">
        <label>Topshiriq nomi</label><InputText v-model="form.title" required maxlength="250" />
        <label>Tavsif</label><Textarea v-model="form.description" rows="4" auto-resize />
        <div class="form-two">
          <div><label>Muhimlik</label><Select v-model="form.priority" :options="[{label:'Past',value:'low'},{label:'Oddiy',value:'normal'},{label:'Yuqori',value:'high'},{label:'Shoshilinch',value:'urgent'}]" option-label="label" option-value="value" /></div>
          <div><label>Bajarish muddati</label><input v-model="form.due_at" type="datetime-local" required class="native-input" /></div>
        </div>
        <div><label>Ijrochilar</label><MultiSelect v-model="form.assignee_ids" :options="users.filter(u => u.id !== auth.user?.id)" option-label="full_name" option-value="id" display="chip" placeholder="Xodimlarni tanlang" class="w-full" /></div>
        <div class="dialog-actions"><Button label="Bekor qilish" severity="secondary" text @click="showCreate = false" /><Button type="submit" label="Topshiriq yaratish" icon="pi pi-check" :loading="saving" :disabled="!form.assignee_ids.length || !form.due_at" /></div>
      </form>
    </Dialog>
  </div>
</template>