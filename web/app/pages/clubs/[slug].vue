<script setup lang="ts">
import type { Club, EventPage } from '~/types/api'

const route = useRoute()
const config = useRuntimeConfig()
const page = computed(() => Math.max(1, Number(route.query.page) || 1))
const { data: club, error } = await useFetch<Club>(() => `/api/clubs/slug/${encodeURIComponent(String(route.params.slug))}`)
if (error.value) {
  const missing = error.value.statusCode === 404
  throw createError({ statusCode: missing ? 404 : 502, message: missing ? 'Такого клуба нет' : 'Не удалось загрузить клуб', fatal: true })
}
const { data: events, error: eventsError } = await useFetch<EventPage>('/api/events', {
  query: { club_id: computed(() => club.value?.id), page, size: 6 },
})
if (eventsError.value) throw createError({ statusCode: 502, message: 'Не удалось загрузить мероприятия', fatal: true })
const pages = computed(() => Math.ceil((events.value?.total ?? 0) / 6))
useSeoMeta({
  title: () => club.value?.name,
  description: () => club.value?.description,
  ogTitle: () => club.value?.name,
  ogDescription: () => club.value?.description,
  ogImage: `${config.public.siteUrl}/og-default.png`,
  ogUrl: () => `${config.public.siteUrl}/clubs/${encodeURIComponent(String(route.params.slug))}`,
  ogType: 'website',
})
</script>

<template>
  <section v-if="club">
    <NuxtLink to="/" class="back">← Вся афиша</NuxtLink>
    <h1>{{ club.name }}</h1>
    <p>{{ club.description }}</p>
    <h2>Мероприятия клуба</h2>
    <p v-if="!events?.total" class="empty">У клуба пока нет мероприятий</p>
    <div v-else class="grid"><EventCard v-for="event in events?.items" :key="event.id" :event="event" /></div>
    <nav v-if="pages > 1" class="pager" aria-label="Страницы">
      <NuxtLink v-if="page > 1" :to="{ query: { page: page - 1 } }">← Раньше</NuxtLink>
      <span>Страница {{ page }} из {{ pages }}</span>
      <NuxtLink v-if="page < pages" :to="{ query: { page: page + 1 } }">Позже →</NuxtLink>
    </nav>
  </section>
</template>
