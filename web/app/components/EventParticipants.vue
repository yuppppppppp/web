<script setup lang="ts">
import type { Participant } from '~/types/api'

const props = defineProps<{ eventId: number }>()
const { data, error, status } = await useFetch<Participant[]>(`/bff/events/${props.eventId}/participants`, { server: false })
const date = (value: string) => new Intl.DateTimeFormat('ru-RU', {
  timeZone: 'Asia/Tomsk', dateStyle: 'short', timeStyle: 'short',
}).format(new Date(value))
</script>

<template>
  <section class="participants">
    <h2>Участники<span v-if="data"> ({{ data.length }})</span></h2>
    <p v-if="status === 'pending'">Загружаем список…</p>
    <p v-else-if="error" class="form__error">Не удалось загрузить список участников.</p>
    <p v-else-if="!data?.length" class="empty">Пока никто не записался.</p>
    <ul v-else class="my-list">
      <li v-for="person in data" :key="person.user_id" class="my-item">
        <span>{{ person.full_name }}</span><time>{{ date(person.created_at) }}</time>
      </li>
    </ul>
  </section>
</template>
