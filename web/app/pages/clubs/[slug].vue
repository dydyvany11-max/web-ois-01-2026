<script setup lang="ts">
import type { Club, EventPage } from '~/types/api'

definePageMeta({ key: route => route.path })

const route = useRoute()
const config = useRuntimeConfig()
const slug = String(route.params.slug)
const { data: club, error: clubError } = await useFetch<Club>(`/api/clubs/slug/${encodeURIComponent(slug)}`)

if (clubError.value || !club.value) {
  const status = clubError.value?.status === 404 ? 404 : 502
  throw createError({ status, message: status === 404 ? 'Клуб не найден' : 'Не удалось загрузить клуб', fatal: true })
}

const page = computed(() => Math.max(1, Number(route.query.page) || 1))
const { data: events, error: eventError } = await useFetch<EventPage>('/api/events', {
  query: { club_id: club.value.id, page, size: 12 },
})
if (eventError.value) {
  throw createError({ status: 502, message: 'Не удалось загрузить мероприятия клуба', fatal: true })
}

useSeoMeta({
  title: () => club.value?.name,
  description: () => club.value?.description,
  ogTitle: () => club.value?.name,
  ogDescription: () => club.value?.description,
  ogImage: new URL('/og-default.png', config.public.siteUrl).href,
  ogUrl: new URL(`/clubs/${encodeURIComponent(slug)}`, config.public.siteUrl).href,
})
</script>

<template>
  <section v-if="club">
    <NuxtLink to="/" class="back">← Вся афиша</NuxtLink>
    <h1>{{ club.name }}</h1>
    <p>{{ club.description }}</p>
    <p v-if="!events?.total" class="empty">У клуба пока нет мероприятий</p>
    <div v-else class="grid">
      <EventCard v-for="event in events.items" :key="event.id" :event="event" />
    </div>
    <nav v-if="events && events.total > events.size" class="pager" aria-label="Страницы">
      <NuxtLink v-if="page > 1" :to="{ query: { page: page - 1 } }">← Раньше</NuxtLink>
      <span>Страница {{ page }}</span>
      <NuxtLink v-if="page * events.size < events.total" :to="{ query: { page: page + 1 } }">Позже →</NuxtLink>
    </nav>
  </section>
</template>
