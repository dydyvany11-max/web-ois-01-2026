<script setup lang="ts">
type Participant = { user_id: number; full_name: string; created_at: string }

const props = defineProps<{ eventId: number }>()
const participants = ref<Participant[]>()
const error = ref('')
let controller: AbortController | undefined

onMounted(async () => {
  controller = new AbortController()
  try {
    participants.value = await $fetch<Participant[]>(`/bff/events/${props.eventId}/participants`, {
      signal: controller.signal,
    })
  }
  catch (e) {
    if (!controller.signal.aborted) error.value = apiErrorMessage(e)
  }
})
onBeforeUnmount(() => controller?.abort())
</script>

<template>
  <section class="event__participants">
    <h2>Участники<template v-if="participants"> ({{ participants.length }})</template></h2>
    <p v-if="error" role="alert">{{ error }}</p>
    <p v-else-if="!participants">Загружаем список…</p>
    <p v-else-if="!participants.length">Записей пока нет.</p>
    <ol v-else>
      <li v-for="person in participants" :key="person.user_id">
        {{ person.full_name }} · <time :datetime="person.created_at">{{ formatDate(person.created_at) }}
          {{ tomskDateTime(person.created_at).time }}</time>
      </li>
    </ol>
  </section>
</template>
