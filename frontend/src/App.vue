<script setup>
import { ref } from 'vue'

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
    <p>Search hotel names to explore the supplied classroom stays.</p>
    <p class="muted">Demo data only. Dates are fixed; no real reservations or payments.</p>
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
          <th scope="col">Stay name</th><th scope="col">Check-in</th><th scope="col">Check-out</th>
        </tr></thead>
        <tbody>
          <template v-for="hotel in hotels" :key="hotel.hotel_id">
            <tr v-for="trip in hotel.trips" :key="trip.trip_id">
              <td>{{ hotel.hotel_id }}</td><td>{{ hotel.hotel_name }}</td>
              <td>{{ hotel.city }}</td><td>{{ hotel.state }}</td><td>{{ hotel.nightly_rate_usd }}</td>
              <td>{{ trip.trip_id }}</td><td>{{ trip.trip_name }}</td>
              <td>{{ trip.check_in }}</td><td>{{ trip.check_out }}</td>
            </tr>
            <tr v-if="!hotel.trips.length">
              <td>{{ hotel.hotel_id }}</td><td>{{ hotel.hotel_name }}</td>
              <td>{{ hotel.city }}</td><td>{{ hotel.state }}</td><td>{{ hotel.nightly_rate_usd }}</td>
              <td colspan="4">No supplied stays for this hotel.</td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>
  </main>
</template>
