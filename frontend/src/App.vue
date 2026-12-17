<script setup>
import { onMounted, ref } from 'vue'
import Discovery from './Discovery.vue'
import ZipLookup from './ZipLookup.vue'
import HotelAssistant from './HotelAssistant.vue'

const users = ref([])
const userId = ref('')
const bookings = ref([])
const historyError = ref('')
const historyLoading = ref(false)
const actionBusy = ref(false)
const notice = ref('')

async function api(path, options) {
  const response = await fetch(`/api${path}`, options)
  const data = response.status === 204 ? null : await response.json()
  if (!response.ok) {
    throw new Error(typeof data?.detail === 'string' ? data.detail : 'Invalid request. Check the selected traveler and stay.')
  }
  return data
}

async function loadHistory() {
  bookings.value = []
  historyError.value = ''
  if (!userId.value) return
  historyLoading.value = true
  try {
    bookings.value = await api(`/bookings?user_id=${encodeURIComponent(userId.value)}`)
  } catch (problem) {
    historyError.value = problem.message
  } finally {
    historyLoading.value = false
  }
}

async function loadUsers() {
  historyError.value = ''
  try {
    users.value = await api('/users')
    userId.value = users.value[0]?.user_id ?? ''
    await loadHistory()
  } catch {
    historyError.value = 'Cannot load travelers. Check the backend and retry.'
  }
}

async function changeBooking(method, bookingId, tripId) {
  if (method === 'DELETE' && !window.confirm('Delete this booking permanently? Cancellation keeps history; deletion removes it.')) return
  actionBusy.value = true
  notice.value = ''
  historyError.value = ''
  try {
    const path = method === 'POST' ? '/bookings' : `/bookings/${encodeURIComponent(bookingId)}`
    const body = method === 'POST' ? { user_id: userId.value, trip_id: tripId }
      : method === 'PATCH' ? { status: 'cancelled' } : undefined
    const result = await api(path, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: body ? JSON.stringify(body) : undefined,
    })
    notice.value = method === 'POST' ? `Simulated booking ${result.booking_id} created.`
      : method === 'PATCH' ? 'Booking cancelled and kept in history.' : 'Booking deleted.'
    await loadHistory()
  } catch (problem) {
    historyError.value = problem.message
  } finally {
    actionBusy.value = false
  }
}

onMounted(loadUsers)
const query = ref('')
const hotels = ref([])
const searched = ref(false)
const busy = ref(false)
const error = ref('')
const submittedQuery = ref('')

async function search() {
  hotels.value = []
  searched.value = false
  error.value = ''
  busy.value = true
  try {
    const response = await fetch(`/api/hotels/search?q=${encodeURIComponent(query.value)}`)
    const data = await response.json()
    if (!response.ok) throw new Error(data.detail || 'Search failed.')
    hotels.value = data.hotels
    submittedQuery.value = data.query
    searched.value = true
  } catch (problem) {
    error.value = problem instanceof TypeError
      ? 'Cannot reach QuikTrip. Check that the backend is running.'
      : problem.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <main>
    <h1>QuikTrip</h1>
    <ZipLookup />
    <Discovery />
    <HotelAssistant />
    <h2>Classroom stays</h2>
    <p>Search hotel names to explore the supplied classroom stays.</p>
    <p class="muted">Demo data only. Dates are fixed; no real reservations or payments.</p>
    <section aria-labelledby="traveler-heading">
      <h2 id="traveler-heading">Demo traveler</h2>
      <label for="traveler">Book and view history as</label>
      <select id="traveler" v-model="userId" :disabled="actionBusy || historyLoading" @change="loadHistory">
        <option v-for="user in users" :key="user.user_id" :value="user.user_id">{{ user.display_name }} ({{ user.user_id }})</option>
      </select>
      <button v-if="!users.length" @click="loadUsers">Retry loading travelers</button>
    </section>
    <form @submit.prevent="search">
      <label for="hotel-name">Hotel name</label>
      <input id="hotel-name" v-model="query" type="search" placeholder="e.g. Harbor Lantern" />
      <button type="submit" :disabled="busy">{{ busy ? 'Searching…' : 'Search' }}</button>
    </form>
    <p v-if="error" role="alert">{{ error }}</p>
    <div role="status" aria-live="polite">
      <p v-if="busy">Searching hotels…</p>
      <p v-else-if="searched && !hotels.length">No hotels found for “{{ submittedQuery }}”. Try another hotel name.</p>
      <p v-else-if="searched">{{ hotels.length }} matching hotel(s) for “{{ submittedQuery }}”.</p>
    </div>
    <div v-if="hotels.length" class="table-scroll">
      <table>
        <caption>Matching hotels and supplied stays</caption>
        <thead><tr>
          <th scope="col">Hotel ID</th><th scope="col">Hotel name</th>
          <th scope="col">City</th><th scope="col">State</th>
          <th scope="col">Nightly rate (USD)</th><th scope="col">Trip ID</th>
          <th scope="col">Stay name</th><th scope="col">Check-in</th><th scope="col">Check-out</th><th scope="col">Booking</th>
        </tr></thead>
        <tbody>
          <template v-for="hotel in hotels" :key="hotel.hotel_id">
            <tr v-for="trip in hotel.trips" :key="trip.trip_id">
              <td>{{ hotel.hotel_id }}</td><td>{{ hotel.hotel_name }}</td>
              <td>{{ hotel.city }}</td><td>{{ hotel.state }}</td><td>{{ hotel.nightly_rate_usd }}</td>
              <td>{{ trip.trip_id }}</td><td>{{ trip.trip_name }}</td>
              <td>{{ trip.check_in }}</td><td>{{ trip.check_out }}</td>
              <td><button :disabled="!userId || actionBusy || historyLoading" @click="changeBooking('POST', null, trip.trip_id)">Book demo stay</button></td>
            </tr>
            <tr v-if="!hotel.trips.length">
              <td>{{ hotel.hotel_id }}</td><td>{{ hotel.hotel_name }}</td>
              <td>{{ hotel.city }}</td><td>{{ hotel.state }}</td><td>{{ hotel.nightly_rate_usd }}</td>
              <td colspan="5">No supplied stays for this hotel.</td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>
    <section aria-labelledby="history-heading">
      <h2 id="history-heading">Booking history</h2>
      <p v-if="notice" role="status">{{ notice }}</p>
      <p v-if="historyError" role="alert">{{ historyError }}</p>
      <button v-if="userId" :disabled="actionBusy || historyLoading" @click="loadHistory">Refresh history</button>
      <p v-if="historyLoading" role="status">Loading history…</p>
      <p v-else-if="userId && !bookings.length && !historyError">No bookings for this traveler.</p>
      <div v-if="bookings.length" class="table-scroll">
        <table>
          <caption>Bookings for {{ userId }}</caption>
          <thead><tr><th scope="col">Booking ID</th><th scope="col">Hotel / stay</th><th scope="col">Dates</th><th scope="col">Booked on</th><th scope="col">Status</th><th scope="col">Actions</th></tr></thead>
          <tbody><tr v-for="booking in bookings" :key="booking.booking_id">
            <td>{{ booking.booking_id }}</td><td>{{ booking.hotel_name }} / {{ booking.trip_name }} ({{ booking.trip_id }})</td>
            <td>{{ booking.check_in }} to {{ booking.check_out }}</td><td>{{ booking.booked_on }}</td><td>{{ booking.status }}</td>
            <td class="actions">
              <button :disabled="actionBusy || historyLoading || booking.status === 'cancelled'" @click="changeBooking('PATCH', booking.booking_id)">Cancel</button>
              <button :disabled="actionBusy || historyLoading" @click="changeBooking('DELETE', booking.booking_id)">Delete</button>
            </td>
          </tr></tbody>
        </table>
      </div>
    </section>
  </main>
</template>
