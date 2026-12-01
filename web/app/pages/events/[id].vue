<script setup lang="ts">
import type { EventItem } from '~/types/api'

definePageMeta({ key: route => route.path })

const route = useRoute()
const config = useRuntimeConfig()

const { data: event, error, refresh } = await useFetch<EventItem>(() => `/api/events/${route.params.id}`)

if (error.value) {
  const notFound = error.value.status === 404 || error.value.status === 422
  throw createError({
    status: notFound ? 404 : 502,
    statusText: notFound ? 'Not Found' : 'Bad Gateway',
    message: notFound ? 'Такого мероприятия нет' : 'Не удалось загрузить мероприятие',
    fatal: true,
  })
}

const STATUS: Record<string, string> = {
  pending: 'На модерации',
  rejected: 'Отклонено',
  cancelled: 'Отменено',
  unavailable: 'Запись недоступна',
}

const seats = useEventSeats(() => event.value!)
const viewers = ref<number | null>(null)
let closeViewers: (() => void) | undefined
onMounted(() => {
  if (!event.value) return
  closeViewers = visibleEventSource(`/bff/live/events/${event.value.id}/viewers`, source => {
    source.addEventListener('viewers', (message) => {
      viewers.value = JSON.parse(message.data)
    })
  }, (connected) => { if (!connected) viewers.value = null })
})
onBeforeUnmount(() => closeViewers?.())

const when = computed(() =>
    event.value ? `${formatDate(event.value.starts_at)}, ${formatTimeRange(event.value.starts_at, event.value.ends_at)}` : '',
)

const description = computed(() =>
    event.value ? `${when.value}, ${event.value.room.name}. ${event.value.description}` : '',
)

useSeoMeta({
  title: () => event.value?.title,
  description,
  ogTitle: () => event.value?.title,
  ogDescription: description,
  ogImage: `${config.public.siteUrl}/og-default.png`,
  ogImageWidth: 1200,
  ogImageHeight: 630,
  ogUrl: () => `${config.public.siteUrl}/events/${route.params.id}`,
  ogType: 'website',
  ogSiteName: 'WEB-ОИС',
  ogLocale: 'ru_RU',
  twitterCard: 'summary_large_image',
})
</script>

<template>
  <article v-if="event" class="event">
    <NuxtLink to="/" class="back">← Вся афиша</NuxtLink>
    <p class="card__club">{{ event.club?.name }}</p>
    <h1>{{ event.title }}</h1>
    <p v-if="STATUS[seats.status]">{{ STATUS[seats.status] }}</p>
    <p v-if="viewers !== null">Сейчас смотрят: {{ viewers }}</p>

    <dl class="facts">
      <dt>Когда</dt>
      <dd>{{ when }}</dd>
      <dt>Где</dt>
      <dd>{{ event.room?.name }}, {{ event.room?.building }}</dd>
      <dt>Места</dt>
      <dd><SeatsLabel :event="event" show-capacity /></dd>
    </dl>

    <p class="event__description">{{ event.description }}</p>

    <RegisterButton v-if="seats.status === 'published'" :event="event" @changed="refresh()" />
  </article>
</template>
