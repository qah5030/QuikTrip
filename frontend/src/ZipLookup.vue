<script setup>
import { onMounted, ref } from 'vue'
const zip = ref('16802'), result = ref(null), error = ref(''), loading = ref(false), configured = ref(null)
onMounted(async () => { try { configured.value = (await (await fetch('/api/health')).json()).geoapify_configured } catch { error.value = 'Backend unavailable.' } })
async function lookup(fixed = false) {
 if (loading.value) return
 if (fixed) zip.value = '16802'
 result.value = null; error.value = ''; loading.value = true
 try {
  const response = await fetch('/api/zip-location?zip=' + encodeURIComponent(zip.value))
  const data = await response.json()
  if (!response.ok) throw new Error(data.detail?.message || 'Location lookup failed.')
  result.value = data
 } catch (e) { error.value = e.message } finally { loading.value = false }
}
</script>
<template>
 <section aria-labelledby="zip-activity-title">
  <h2 id="zip-activity-title">Public API activity · ZIP location</h2>
  <p>Backend Geoapify key: {{ configured === null ? 'checking' : configured ? 'configured' : 'not configured' }}. This status does not prove a successful provider call.</p>
  <form @submit.prevent="lookup()"><label for="location-zip">Location ZIP code</label> <input id="location-zip" v-model="zip" maxlength="5" inputmode="numeric" /> <button :disabled="loading">Look up entered ZIP</button> <button type="button" :disabled="loading" @click="lookup(true)">Look up ZIP 16802</button></form>
  <p v-if="loading" role="status">Requesting Geoapify location…</p><p v-if="error" role="alert">{{ error }}</p>
  <table v-if="result"><caption>Returned location for ZIP {{ result.zip }}</caption><thead><tr><th>ZIP</th><th>Location</th><th>Latitude</th><th>Longitude</th><th>Source</th></tr></thead><tbody><tr><td>{{ result.zip }}</td><td>{{ result.location }}</td><td>{{ result.latitude }}</td><td>{{ result.longitude }}</td><td>{{ result.provider }}</td></tr></tbody></table>
 </section>
</template>
