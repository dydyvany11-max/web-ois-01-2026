<script setup lang="ts">
import type { EventItem } from '~/types/api'

definePageMeta({ key: route => route.path })
useSeoMeta({ title: 'Изменить мероприятие', robots: 'noindex' })

const route = useRoute()
const user = useUser()
const forbidden = () => createError({ status: 403, message: 'Изменять мероприятие могут организаторы его клуба', fatal: true })
if (!user.value || user.value.role === 'student') throw forbidden()

const id = String(route.params.id)
if (!/^\d+$/.test(id)) throw createError({ status: 404, message: 'Мероприятие не найдено', fatal: true })
const { data: event, error } = await useFetch<EventItem>(`/api/events/${id}`)
if (error.value?.status === 404 && user.value.role !== 'admin') throw forbidden()
if (error.value || !event.value) {
  const status = error.value?.status || 502
  throw createError({ status, message: 'Не удалось открыть мероприятие', fatal: true })
}
if (!canManageEvent(user.value, event.value.club_id)) throw forbidden()
</script>

<template>
  <EventForm v-if="event" :initial="event" />
</template>
