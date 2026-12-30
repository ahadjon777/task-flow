<script setup>
import { onMounted, ref } from 'vue'
import api from '../services/api'

const loading = ref(false)
const error = ref('')
const report = ref(null)
const fromDate = ref('')
const toDate = ref('')

async function loadReport() {
  loading.value = true
  error.value = ''
  try {
    const params = {}
    if (fromDate.value) params.from = fromDate.value
    if (toDate.value) params.to = toDate.value
    const { data } = await api.get('/reports/summary/', { params })
    report.value = data
  } catch (err) {
    error.value = err.response?.data?.detail || 'Hisobotni yuklashda xatolik yuz berdi.'
  } finally {
    loading.value = false
  }
}
function resetFilters() {
  fromDate.value = ''
  toDate.value = ''
  loadReport()
}
onMounted(loadReport)
</script>

<template>
  <section class="page-container">
    <div class="page-heading">
      <div><p class="eyebrow">TAHLIL VA NAZORAT</p><h1>Hisobotlar</h1><p class="muted">Topshiriqlar holati va xodimlar kesimidagi natijalar.</p></div>
      <Button label="Yangilash" icon="pi pi-refresh" :loading="loading" @click="loadReport" />
    </div>
    <div class="filters-panel">
      <label>Dan<InputText v-model="fromDate" type="date" /></label>
      <label>Gacha<InputText v-model="toDate" type="date" /></label>
      <Button label="Qo‘llash" icon="pi pi-filter" :disabled="loading" @click="loadReport" />
      <Button label="Tozalash" severity="secondary" text @click="resetFilters" />
    </div>
    <Message v-if="error" severity="error">{{ error }}</Message>
    <div v-if="loading && !report" class="loading-state">Hisobot yuklanmoqda...</div>
    <template v-if="report">
      <div class="report-cards">
        <article class="report-card"><span>Jami topshiriqlar</span><strong>{{ report.totals.total }}</strong></article>
        <article class="report-card"><span>Biriktirilgan</span><strong>{{ report.totals.assigned }}</strong></article>
        <article class="report-card"><span>Jarayonda</span><strong>{{ report.totals.in_progress }}</strong></article>
        <article class="report-card"><span>Tekshiruvda</span><strong>{{ report.totals.awaiting_review }}</strong></article>
        <article class="report-card"><span>Qaytarilgan</span><strong>{{ report.totals.returned }}</strong></article>
        <article class="report-card"><span>Tasdiqlangan</span><strong>{{ report.totals.approved }}</strong></article>
        <article class="report-card overdue"><span>Muddati o‘tgan</span><strong>{{ report.totals.overdue }}</strong></article>
      </div>
      <div class="panel">
        <div class="panel-heading"><div><h2>Xodimlar kesimida</h2><p class="muted">Faqat ko‘rish huquqingiz mavjud bo‘lgan xodimlar.</p></div></div>
        <DataTable :value="report.employees" stripedRows responsiveLayout="scroll" emptyMessage="Ma’lumot topilmadi">
          <Column field="name" header="Xodim" /><Column field="position" header="Lavozimi" />
          <Column field="assigned" header="Biriktirilgan" /><Column field="in_progress" header="Jarayonda" />
          <Column field="submitted" header="Tekshiruvda" /><Column field="approved" header="Tasdiqlangan" />
          <Column field="returned" header="Qaytarilgan" />
        </DataTable>
      </div>
      <p class="report-footnote">Hisobot shakllantirilgan vaqt: {{ new Date(report.generated_at).toLocaleString('uz-UZ') }}</p>
    </template>
  </section>
</template>
