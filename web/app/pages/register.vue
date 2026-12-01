<script setup lang="ts">
import type { User } from '~/types/api'

const route = useRoute()
const user = useUser()
const next = computed(() => safeNext(route.query.next))
const form = reactive({ full_name: '', email: '', password: '' })
const fields = ref<Record<string, string>>({})
const error = ref('')
const pending = ref(false)
const accountCreated = ref(false)
const ready = ref(false)
onMounted(() => { ready.value = true })

async function submit() {
  fields.value = {}
  error.value = ''
  pending.value = true
  try {
    user.value = await $fetch<User>('/bff/register', { method: 'POST', body: form })
    await navigateTo(next.value)
  }
  catch (e) {
    const data = (e as { data?: { fields?: Record<string, string>; accountCreated?: boolean } }).data
    fields.value = data?.fields ?? {}
    accountCreated.value = data?.accountCreated ?? false
    if (!Object.keys(fields.value).length) error.value = apiErrorMessage(e)
  }
  finally {
    pending.value = false
  }
}

useSeoMeta({ title: 'Регистрация', robots: 'noindex' })
</script>

<template>
  <form class="form" @submit.prevent="submit">
    <h1>Регистрация</h1>
    <label class="field">
      <span>Имя</span>
      <input v-model.trim="form.full_name" autocomplete="name" required minlength="2" maxlength="200"
        :aria-invalid="!!fields.full_name" :aria-describedby="fields.full_name ? 'name-error' : undefined">
      <span v-if="fields.full_name" id="name-error" class="form__error" role="alert">{{ fields.full_name }}</span>
    </label>
    <label class="field">
      <span>Email</span>
      <input v-model.trim="form.email" type="email" autocomplete="username" required
        :aria-invalid="!!fields.email" :aria-describedby="fields.email ? 'email-error' : undefined">
      <span v-if="fields.email" id="email-error" class="form__error" role="alert">{{ fields.email }}</span>
    </label>
    <label class="field">
      <span>Пароль</span>
      <input v-model="form.password" type="password" autocomplete="new-password" required minlength="15" maxlength="128"
        :aria-invalid="!!fields.password" :aria-describedby="fields.password ? 'password-error' : 'password-hint'">
      <span id="password-hint" class="form__hint">Не короче 15 символов.</span>
      <span v-if="fields.password" id="password-error" class="form__error" role="alert">{{ fields.password }}</span>
    </label>
    <p v-if="error" class="form__error" role="alert">{{ error }}</p>
    <button v-if="!accountCreated" class="button" :disabled="!ready || pending">{{ pending ? 'Регистрируем…' : 'Зарегистрироваться' }}</button>
    <NuxtLink :to="{ path: '/login', query: { next } }">Войти</NuxtLink>
  </form>
</template>
