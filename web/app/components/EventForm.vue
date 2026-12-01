<script setup lang="ts">
import type { Club, EventItem, Room } from '~/types/api'

const props = defineProps<{ initial?: EventItem }>()
const editing = Boolean(props.initial)

const { data: options, error: optionsError } = await useFetch<{ clubs: Club[], rooms: Room[] }>('/bff/event-form')
if (optionsError.value) {
  throw createError({ status: optionsError.value.status || 502, message: 'Не удалось загрузить параметры формы', fatal: true })
}

const onlyClub = options.value?.clubs.length === 1 ? options.value.clubs[0]!.id : null
const startParts = props.initial && tomskDateTime(props.initial.starts_at)
const endParts = props.initial && tomskDateTime(props.initial.ends_at)

const form = reactive({
  title: props.initial?.title ?? '',
  description: props.initial?.description ?? '',
  club_id: props.initial?.club_id ?? onlyClub,
  room_id: props.initial?.room_id ?? null,
  date: startParts?.date ?? '',
  endDate: endParts?.date === startParts?.date ? '' : (endParts?.date ?? ''),
  start: startParts?.time ?? '18:00',
  end: endParts?.time ?? '20:00',
  capacity: props.initial?.capacity ?? 30,
})
const room = computed(() => options.value?.rooms.find(r => r.id === form.room_id))

const error = ref('')
const pending = ref(false)

const tomsk = (date: string, time: string) => `${date}T${time}:00+07:00`

async function submit() {
  error.value = ''
  pending.value = true
  try {
    const saved = await $fetch<EventItem>(props.initial ? `/bff/events/${props.initial.id}` : '/bff/events', {
      method: props.initial ? 'PATCH' : 'POST',
      body: {
        title: form.title,
        description: form.description,
        ...(!editing ? { club_id: form.club_id } : {}),
        room_id: form.room_id,
        starts_at: tomsk(form.date, form.start),
        ends_at: tomsk(form.endDate || form.date, form.end),
        capacity: form.capacity,
      },
    })
    await refreshNuxtData(`event-${saved.id}`)
    await navigateTo(`/events/${saved.id}`)
  }
  catch (e) {
    error.value = apiErrorMessage(e)
  }
  finally {
    pending.value = false
  }
}
</script>

<template>
  <form class="form form--wide" @submit.prevent="submit">
    <h1>{{ editing ? 'Изменить мероприятие' : 'Новое мероприятие' }}</h1>

    <label class="field">
      <span>Название</span>
      <input v-model.trim="form.title" required minlength="3" maxlength="200">
    </label>

    <label class="field">
      <span>Описание</span>
      <textarea v-model.trim="form.description" rows="4" maxlength="5000" />
    </label>

    <div class="form__row">
      <label class="field">
        <span>Клуб</span>
        <select v-model.number="form.club_id" :disabled="editing" required>
          <option :value="null" disabled>Выберите клуб</option>
          <option v-for="club in options?.clubs" :key="club.id" :value="club.id">{{ club.name }}</option>
        </select>
      </label>
      <label class="field">
        <span>Аудитория</span>
        <select v-model.number="form.room_id" required>
          <option :value="null" disabled>Выберите аудиторию</option>
          <option v-for="r in options?.rooms" :key="r.id" :value="r.id">{{ r.name }} — до {{ r.capacity }} мест</option>
        </select>
      </label>
    </div>

    <div class="form__row">
      <label class="field">
        <span>Дата</span>
        <input v-model="form.date" type="date" required>
      </label>
      <label class="field">
        <span>Начало</span>
        <input v-model="form.start" type="time" required>
      </label>
      <label class="field">
        <span>Конец</span>
        <input v-model="form.end" type="time" required>
      </label>
      <label class="field">
        <span>Мест</span>
        <input v-model.number="form.capacity" type="number" required min="1" :max="room?.capacity ?? 1000">
      </label>
    </div>

    <label class="field">
      <span>Дата окончания, если отличается</span>
      <input v-model="form.endDate" type="date" :min="form.date || undefined">
    </label>
    <p class="form__hint">
      Время по Томску. <template v-if="!editing">После создания мероприятие уходит на модерацию.</template>
    </p>
    <p v-if="error" class="form__error" role="alert">{{ error }}</p>
    <button class="button" :disabled="pending">{{ pending ? 'Сохраняем…' : editing ? 'Сохранить' : 'Создать' }}</button>
  </form>
</template>
