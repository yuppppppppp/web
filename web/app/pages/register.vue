<script setup lang="ts">
import type { User } from '~/types/api'

const user = useUser()
const route = useRoute()
const fullName = ref('')
const email = ref('')
const password = ref('')
const errors = ref<Record<string, string>>({})
const pending = ref(false)
const next = computed(() => {
  const target = String(route.query.next ?? '/')
  return target.startsWith('/') && !target.startsWith('//') && !target.startsWith('/\\') ? target : '/'
})

function assignErrors(error: unknown) {
  const detail = (error as { data?: { detail?: unknown } })?.data?.detail
  const result: Record<string, string> = {}
  if (Array.isArray(detail)) {
    for (const item of detail as { loc?: unknown[], msg?: string }[]) {
      const field = String(item.loc?.at(-1) ?? '')
      if (field === 'email') result.email = 'Проверьте адрес почты'
      if (field === 'password') result.password = 'Пароль — не короче 15 символов'
      if (field === 'full_name') result.full_name = 'Введите имя (не менее 2 символов)'
    }
  } else if (typeof detail === 'string') {
    result.email = detail.includes('зарегистрирован') ? detail : 'Не удалось создать аккаунт'
  } else {
    result.form = 'Не удалось связаться с сервером. Попробуйте ещё раз.'
  }
  errors.value = result
}

async function submit() {
  errors.value = {}
  pending.value = true
  try {
    user.value = await $fetch<User>('/bff/register', {
      method: 'POST',
      body: { email: email.value, full_name: fullName.value, password: password.value },
    })
    await navigateTo(next.value)
  } catch (error) {
    assignErrors(error)
  } finally {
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
      <input v-model.trim="fullName" autocomplete="name" required minlength="2" maxlength="200">
      <small v-if="errors.full_name" class="form__error">{{ errors.full_name }}</small>
    </label>
    <label class="field">
      <span>Email</span>
      <input v-model.trim="email" type="email" autocomplete="email" required>
      <small v-if="errors.email" class="form__error">{{ errors.email }}</small>
    </label>
    <label class="field">
      <span>Пароль</span>
      <input v-model="password" type="password" autocomplete="new-password" required minlength="15">
      <small v-if="errors.password" class="form__error">{{ errors.password }}</small>
    </label>
    <p v-if="errors.form" class="form__error" role="alert">{{ errors.form }}</p>
    <button class="button" :disabled="pending">{{ pending ? 'Создаём аккаунт…' : 'Зарегистрироваться' }}</button>
    <p>Уже есть аккаунт? <NuxtLink to="/login">Войти</NuxtLink></p>
  </form>
</template>
