<script setup lang="ts">
import type { EventItem } from '~/types/api'

definePageMeta({ middleware: 'organizer' })
const route = useRoute()
const user = useUser()
const { data: event, error } = await useFetch<EventItem>(() => `/api/events/${route.params.id}`, { $fetch: useRequestFetch() })
if (error.value) throw createError({ statusCode: error.value.statusCode === 404 ? 404 : 502, message: 'Не удалось загрузить мероприятие', fatal: true })
if (event.value && user.value?.role !== 'admin' && !user.value?.clubs.some(club => club.id === event.value?.club_id)) {
  throw createError({ statusCode: 403, statusMessage: 'Forbidden', message: 'Нет прав на изменение мероприятия', fatal: true })
}
useSeoMeta({ title: 'Изменить мероприятие', robots: 'noindex' })
</script>

<template><EventForm v-if="event" mode="edit" :event="event" /></template>
