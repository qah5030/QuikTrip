<script setup>
import { onMounted, ref } from 'vue'

const travelers = ref([])
const hotels = ref([])
const bookings = ref([])
const travelerId = ref('')
const hotelId = ref('')
const checkIn = ref('')
const checkOut = ref('')
const guests = ref(1)
const message = ref('')
const ready = ref(false)
const saving = ref(false)

async function request(path, options) {
  const response = await fetch(`/api${path}`, options)
  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    throw new Error(typeof data.detail === 'string' ? data.detail : 'Check your dates and try again.')
  }
  return response.json()
}

async function loadHistory() {
  bookings.value = []
  try {
    bookings.value = await request(`/bookings?traveler_id=${travelerId.value}`)
  } catch (error) {
    message.value = error.message
  }
}

async function bookStay() {
  saving.value = true
  message.value = ''
  try {
    await request('/bookings', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        traveler_id: Number(travelerId.value),
        hotel_id: Number(hotelId.value),
        check_in: checkIn.value,
        check_out: checkOut.value,
        guests: Number(guests.value),
      }),
    })
    message.value = 'Your simulated stay is booked. No payment was taken.'
    await loadHistory()
  } catch (error) {
    message.value = error.message
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  try {
    ;[travelers.value, hotels.value] = await Promise.all([
      request('/travelers'), request('/hotels'),
    ])
    travelerId.value = travelers.value[0]?.id ?? ''
    hotelId.value = hotels.value[0]?.id ?? ''
    await loadHistory()
    ready.value = true
  } catch {
    message.value = 'Could not load Quik Trip. Make sure the backend is running, then refresh.'
  }
})
</script>

<template>
  <main>
    <header>
      <h1>Quik Trip</h1>
      <p>Browse hotels, book a stay, and view your booking history.</p>
      <p class="muted">Demo only. All bookings are simulated.</p>
    </header>

    <p v-if="message" role="status">{{ message }}</p>

    <template v-if="ready">
      <label>
        Demo traveler
        <select v-model="travelerId" @change="loadHistory">
          <option v-for="traveler in travelers" :key="traveler.id" :value="traveler.id">
            {{ traveler.name }}
          </option>
        </select>
      </label>

      <section aria-labelledby="hotels-heading">
        <h2 id="hotels-heading">Hotels</h2>
        <div class="hotels">
          <article v-for="hotel in hotels" :key="hotel.id">
            <h3>{{ hotel.name }}</h3>
            <p>{{ hotel.city }}</p>
            <p>${{ hotel.nightly_rate }} USD / night</p>
          </article>
        </div>
      </section>

      <section aria-labelledby="booking-heading">
        <h2 id="booking-heading">Book a stay</h2>
        <form @submit.prevent="bookStay">
          <label>Hotel
            <select v-model="hotelId" required>
              <option v-for="hotel in hotels" :key="hotel.id" :value="hotel.id">{{ hotel.name }}</option>
            </select>
          </label>
          <label>Check-in <input v-model="checkIn" type="date" required /></label>
          <label>Check-out <input v-model="checkOut" type="date" :min="checkIn" required /></label>
          <label>Guests <input v-model="guests" type="number" min="1" max="4" required /></label>
          <button :disabled="saving" type="submit">{{ saving ? 'Booking…' : 'Book demo stay' }}</button>
        </form>
      </section>

      <section aria-labelledby="history-heading">
        <h2 id="history-heading">Booking history</h2>
        <p v-if="!bookings.length">No bookings yet for this traveler.</p>
        <ul v-else>
          <li v-for="booking in bookings" :key="booking.id">
            <strong>{{ booking.hotel_name }}</strong> — {{ booking.check_in }} to {{ booking.check_out }}
            <p>{{ booking.guests }} guest(s) · ${{ booking.total }} USD · {{ booking.status }}</p>
          </li>
        </ul>
      </section>
    </template>
  </main>
</template>
