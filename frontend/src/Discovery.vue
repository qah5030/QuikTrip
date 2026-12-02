<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

const zip = ref('')
const state = ref('idle')
const message = ref('')
const result = ref(null)
const selected = ref('')
const mapElement = ref(null)
const mapError = ref(false)
const savedIds = ref(new Set())
const savingIds = ref(new Set())
const statusReady = ref(false)
const storageMessage = ref('')
const storageError = ref('')
const money = cents => new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(cents / 100)

async function localRequest(path, options) {
  const response = await fetch(path, options)
  const data = response.status === 204 ? null : await response.json()
  if (!response.ok) {
    const problem = new Error(data.detail?.message || (typeof data.detail === 'string' ? data.detail : 'Local storage request failed.'))
    problem.code = data.detail?.code
    throw problem
  }
  return data
}

async function loadStatus() {
  statusReady.value = false
  try {
    const data = await localRequest('/api/local/status')
    savedIds.value = new Set(data.saved_ids)
    statusReady.value = true
    storageError.value = ''
  } catch { storageError.value = 'Cannot check saved hotel status. Retry before adding or removing hotels.' }
}

async function changeLocal(hotel, remove = false) {
  if (!result.value || savingIds.value.has(hotel.place_id)) return
  savingIds.value.add(hotel.place_id)
  storageError.value = ''
  storageMessage.value = ''
  try {
    if (remove) {
      await localRequest(`/api/local/hotels/${encodeURIComponent(hotel.place_id)}`, { method: 'DELETE' })
      savedIds.value.delete(hotel.place_id)
      if (result.value.source === 'local') {
        result.value.hotels = result.value.hotels.filter(h => h.place_id !== hotel.place_id)
        if (selected.value === hotel.place_id) selected.value = ''
        layers.clearLayers()
        markers.clear()
        draw()
        state.value = result.value.hotels.length ? 'results' : 'empty'
      }
      storageMessage.value = 'Removed from local storage, including ZIP associations and simulated nightly records.'
    } else {
      await localRequest('/api/local/hotels', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ hotel, center: result.value.center }) })
      savedIds.value.add(hotel.place_id)
      storageMessage.value = 'Saved locally. Search this ZIP again to view the dated simulated rates and room counts.'
    }
  } catch (problem) { storageError.value = problem.message }
  finally { savingIds.value.delete(hotel.place_id) }
}

let map, layers, requestController
const markers = new Map()
let sequence = 0

onMounted(() => {
  loadStatus()
  map = L.map(mapElement.value).setView([39.5, -98.35], 3)
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
  }).on('tileerror', () => { mapError.value = true }).addTo(map)
  layers = L.layerGroup().addTo(map)
})
onBeforeUnmount(() => { requestController?.abort(); map?.remove() })

function choose(hotel, fromMap = false) {
  selected.value = hotel.place_id
  for (const [id, item] of markers) {
    item.setZIndexOffset(id === hotel.place_id ? 1000 : 0)
    item.getElement()?.setAttribute('aria-pressed', String(id === hotel.place_id))
    item.getElement()?.classList.toggle('selected-marker', id === hotel.place_id)
  }
  const marker = markers.get(hotel.place_id)
  map.closePopup()
  marker?.openPopup()
  map.panTo([hotel.latitude, hotel.longitude])
  if (fromMap) {
    const index = result.value.hotels.findIndex(h => h.place_id === hotel.place_id)
    nextTick(() => {
      const button = document.getElementById(`discovery-hotel-${index}`)
      button?.focus({ preventScroll: true })
      button?.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
    })
  }
}

function draw() {
  const { center, hotels, radius_m } = result.value
  const searchArea = L.circle([center.latitude, center.longitude], { radius: radius_m, color: '#386b81', fillOpacity: 0.03 }).addTo(layers)
  L.circleMarker([center.latitude, center.longitude], { radius: 5, color: '#182e40' })
    .bindTooltip('Resolved ZIP search point').addTo(layers)
  hotels.forEach((hotel, index) => {
    const icon = L.divIcon({ className: 'hotel-marker', html: `<span>${index + 1}</span>`, iconSize: [32, 32], iconAnchor: [16, 16] })
    const marker = L.marker([hotel.latitude, hotel.longitude], { icon, title: `Select hotel ${index + 1}: ${hotel.name}`, keyboard: true })
    // Provider strings are text, never popup HTML.
    const popup = document.createElement('div')
    const title = document.createElement('strong')
    title.textContent = hotel.name
    popup.append(title, document.createElement('br'), document.createTextNode(hotel.address || 'Address unavailable'))
    marker.bindPopup(popup).on('click', () => choose(hotel, true)).addTo(layers)
    marker.getElement()?.setAttribute('aria-label', `Select hotel ${index + 1}: ${hotel.name}`)
    marker.getElement()?.setAttribute('aria-pressed', 'false')
    marker.getElement()?.addEventListener('keydown', event => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault()
        event.stopPropagation()
        choose(hotel, true)
      }
    })
    markers.set(hotel.place_id, marker)
  })
  map.fitBounds(searchArea.getBounds(), { padding: [15, 15] })
  nextTick(() => map.invalidateSize())
}

async function search() {
  const id = ++sequence
  requestController?.abort()
  result.value = null
  selected.value = ''
  layers?.clearLayers()
  markers.clear()
  message.value = ''
  storageMessage.value = ''
  if (!/^[0-9]{5}$/.test(zip.value)) {
    state.value = 'invalid'
    message.value = 'Enter exactly five ZIP-code digits, including any leading zeros.'
    return
  }
  state.value = 'loading'
  requestController = new AbortController()
  const timer = setTimeout(() => requestController?.abort(), 30000)
  try {
    // A local failure stops here; only successful empty local results allow API fallback.
    let data = await localRequest(`/api/local/search?zip=${encodeURIComponent(zip.value)}`, { signal: requestController.signal })
    if (!data.hotels.length) {
      data = await localRequest(`/api/discovery?zip=${encodeURIComponent(zip.value)}`, { signal: requestController.signal })
      data.source = 'api'
    }
    if (id !== sequence) return
    await loadStatus()
    result.value = data
    state.value = data.hotels.length ? 'results' : 'empty'
    try { draw() } catch { mapError.value = true }
  } catch (problem) {
    if (id !== sequence) return
    state.value = problem.code === 'unresolved_zip' ? 'unresolved' : 'error'
    message.value = problem.name === 'AbortError' ? 'Search timed out. Please retry.' : 'Could not reach the search service. Check the backend and retry.'
  } finally { clearTimeout(timer) }
}
</script>

<template>
  <section class="discovery" aria-labelledby="discovery-title">
    <p class="eyebrow">LIVE HOTEL DISCOVERY</p>
    <h2 id="discovery-title">A place to start your next stay</h2>
    <p>Explore hotels within 5 km of a U.S. ZIP-code location.</p>
    <form @submit.prevent="search" novalidate>
      <div><label for="discovery-zip">U.S. ZIP code</label>
        <input id="discovery-zip" v-model="zip" type="text" inputmode="numeric" autocomplete="postal-code" maxlength="5" placeholder="e.g. 02108" aria-describedby="zip-help" :aria-invalid="state === 'invalid'" />
      </div>
      <button type="submit" :disabled="state === 'loading'">{{ state === 'loading' ? 'Searching…' : 'Find nearby hotels' }}</button>
    </form>
    <p id="zip-help" class="muted">Five digits, including leading zeros. The center is the provider’s ZIP point, not your current position or the whole ZIP area.</p>
    <p v-if="message" role="alert" class="discovery-error">{{ message }}</p>
    <div role="status" aria-live="polite" aria-atomic="true">
      <p v-if="state === 'idle'">Enter a ZIP code to begin.</p>
      <p v-if="state === 'loading'">Resolving the ZIP code and looking for nearby hotels…</p>
      <p v-if="result"><strong>{{ result.source === 'local' ? 'Saved locally — your saved subset' : 'API results' }}</strong></p>
      <p v-if="result"><strong>{{ result.hotels.length }} hotel(s)</strong> within 5 km of {{ result.center.label }}.</p>
      <p v-if="state === 'empty'">{{ result?.source === 'local' ? 'No locally saved hotels remain. Search again to find API results.' : 'No displayable nearby hotels were returned. Try another ZIP code.' }}</p>
      <p v-if="selected && result">Selected: {{ result.hotels.find(h => h.place_id === selected)?.name }}</p>
    </div>
    <p v-if="storageError" role="alert">{{ storageError }} <button @click="loadStatus">Retry saved status</button></p>
    <p v-if="storageMessage" role="status">{{ storageMessage }}</p>
    <p v-if="result?.source === 'local'"><strong>Simulated course data:</strong> dated nightly rates and rooms below are fictional database values, not provider inventory.</p>
    <div class="discovery-layout" :aria-busy="state === 'loading'">
      <ol class="hotel-list" aria-label="Nearby hotels">
        <li v-for="(hotel, index) in result?.hotels || []" :key="hotel.place_id" :class="{ selected: selected === hotel.place_id }">
          <button :id="`discovery-hotel-${index}`" :aria-pressed="selected === hotel.place_id" @click="choose(hotel)">
            <strong>{{ index + 1 }}. {{ hotel.name }}</strong>
            <span>{{ hotel.address || 'Address unavailable' }}</span>
            <small>{{ (hotel.distance_m / 1000).toFixed(2) }} km from ZIP point · {{ hotel.latitude.toFixed(5) }}, {{ hotel.longitude.toFixed(5) }}</small>
          </button>
          <div class="local-actions">
            <button :disabled="!statusReady || savedIds.has(hotel.place_id) || savingIds.has(hotel.place_id)" @click="changeLocal(hotel)">{{ savedIds.has(hotel.place_id) ? 'Saved locally' : savingIds.has(hotel.place_id) ? 'Saving…' : 'Add to Local' }}</button>
            <button v-if="savedIds.has(hotel.place_id)" :disabled="!statusReady || savingIds.has(hotel.place_id)" @click="changeLocal(hotel, true)">Remove from Local</button>
          </div>
          <div v-if="hotel.nights" class="local-nights"><strong>Simulated course data</strong>
            <p v-if="!hotel.nights.length">No dated simulated records are available.</p>
            <ul><li v-for="night in hotel.nights" :key="night.stay_date">{{ night.stay_date }}: {{ money(night.nightly_rate_cents) }} · {{ night.rooms_available }} rooms</li></ul>
          </div>
        </li>
      </ol>
      <div><div ref="mapElement" class="discovery-map" role="region" aria-label="Nearby hotels map"></div>
        <p v-if="mapError" role="status">Some map imagery could not load. Hotel coordinates and list selection remain available.</p>
      </div>
    </div>
    <p class="muted">Location data: <a href="https://www.geoapify.com/">Powered by Geoapify</a>. Live API searches return up to 50 results; saved local results are your saved subset. Coverage varies and this is not an exhaustive inventory. No room availability, prices, ratings, or booking confirmation are provided.</p>
    <p v-if="result?.limit_reached">The provider result limit was reached; additional hotels may exist.</p>
    <p v-if="result?.omitted_count">{{ result.omitted_count }} record(s) could not be displayed because an identifier or valid in-radius coordinates were unavailable.</p>
  </section>
</template>
