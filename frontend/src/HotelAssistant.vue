<script setup>
import { onMounted, ref } from 'vue'
const question = ref('Which saved hotels in ZIP 02108 have a room from October 10 to October 12, 2026 for under $250 total?')
const busy = ref(false)
const provider = ref('the configured model service')
onMounted(async () => {
  try {
    const response = await fetch('/api/chat/config')
    if (response.ok) provider.value = (await response.json()).provider
  } catch { /* A question request will display configuration/connection failures. */ }
})
const result = ref(null)
const error = ref('')
const errorTrace = ref(null)
const money = cents => new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(cents / 100)
async function ask() {
  error.value = ''
  result.value = null
  errorTrace.value = null
  if (!question.value.trim()) { error.value = 'Enter a hotel question.'; return }
  busy.value = true
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), 105000)
  try {
    const info = await fetch('/api/chat/config', { signal: controller.signal })
    if (info.ok) provider.value = (await info.json()).provider
    const response = await fetch('/api/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: question.value }), signal: controller.signal })
    const data = await response.json()
    if (!response.ok) {
      errorTrace.value = data.detail?.trace
      throw new Error(data.detail?.message || (typeof data.detail === 'string' ? data.detail : 'The hotel assistant could not answer.'))
    }
    result.value = data
  } catch (problem) {
    error.value = problem.name === 'AbortError' ? 'The assistant timed out. Please retry.' : problem.message
  } finally { clearTimeout(timer); busy.value = false }
}
</script>
<template>
  <section class="discovery assistant" aria-labelledby="assistant-title">
    <p class="eyebrow">YOUR SAVED HOTEL ASSISTANT</p>
    <h2 id="assistant-title">Compare stays with local evidence</h2>
    <p>Save hotels above, then ask about dates, budgets, or availability. Your question and limited saved hotel records are sent to {{ provider }} through the backend.</p>
    <p><strong>Simulated course data:</strong> October 10–14, 2026 initially has $100/night and 20 rooms per saved hotel. These are fictional classroom values. This assistant does not book stays.</p>
    <form @submit.prevent="ask">
      <label for="hotel-question">Hotel question</label>
      <textarea id="hotel-question" v-model="question" rows="3" maxlength="2000" :disabled="busy" aria-describedby="question-help"></textarea>
      <button :disabled="busy" type="submit">{{ busy ? 'Checking saved records…' : 'Ask hotel assistant' }}</button>
    </form>
    <p id="question-help" class="muted">Use explicit dates and room count. Checkout is excluded; missing nights do not count as available.</p>
    <p v-if="busy" role="status">Preparing a focused query, validating read-only retrieval, then asking {{ provider }} to explain the matching records…</p>
    <p v-if="error" role="alert" class="discovery-error">{{ error }}</p>
    <div v-if="result" role="status" aria-live="polite">
      <h3>{{ result.answer.status === 'answer' ? 'Answer from your saved records' : result.answer.status === 'no_matches' ? 'No matching saved hotels' : 'Insufficient local data' }}</h3>
      <p>{{ result.answer.summary }}</p>
      <p>Answers use at most 30 matching local records. Broad searches may be incomplete; ask a focused question.</p>
    </div>
    <div v-if="result" class="assistant-cards">
      <article v-for="record in result.records" :key="record.hotel_id" class="assistant-card">
        <h3>{{ record.name || 'Hotel name unavailable' }}</h3>
        <p>{{ record.address || 'Address unavailable' }} · ZIP associations: {{ record.zips.join(', ') }}</p>
        <p v-if="result.answer.recommendations.some(r => r.hotel_id === record.hotel_id)">{{ result.answer.recommendations.find(r => r.hotel_id === record.hotel_id)?.reason }}</p>
        <p v-if="record.check_in"><strong>{{ record.check_in }} → {{ record.check_out }} (checkout excluded)</strong> · {{ record.rooms_required }} room(s) · <strong>Simulated total: {{ money(record.total_cost_cents) }}</strong></p>
        <p v-else>No stay dates requested; the entries below are dated simulated records, not a stay total.</p>
        <p v-if="!record.nights.length">No dated simulated records are available for this hotel.</p>
        <ul><li v-for="night in record.nights" :key="night.stay_date">{{ night.stay_date }}: {{ money(night.nightly_rate_cents) }} per room · {{ night.rooms_available }} rooms</li></ul>
      </article>
    </div>
    <details v-if="result || errorTrace" class="query-trace">
      <summary>Show question, proposed SQL, checked retrieval, and model-request evidence</summary>
      <pre>{{ JSON.stringify(result?.trace || errorTrace, null, 2) }}</pre>
    </details>
  </section>
</template>
