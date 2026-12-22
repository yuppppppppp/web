<script setup lang="ts">
import type { Club, EventItem, Room } from '~/types/api'

const props = defineProps<{ mode: 'create' | 'edit', event?: EventItem }>()
const { data: options } = await useFetch<{ clubs: Club[], rooms: Room[] }>('/bff/event-form')
const tomskPart = (value: string, part: 'date' | 'time') => {
  const date = new Date(value)
  return part === 'date'
    ? new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Tomsk' }).format(date)
    : new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Tomsk', hour: '2-digit', minute: '2-digit' }).format(date)
}
const form = reactive({
  title: props.event?.title ?? '', description: props.event?.description ?? '',
  club_id: props.event?.club_id ?? (options.value?.clubs.length === 1 ? options.value.clubs[0]!.id : null),
  room_id: props.event?.room_id ?? null as number | null,
  date: props.event ? tomskPart(props.event.starts_at, 'date') : '',
  start: props.event ? tomskPart(props.event.starts_at, 'time') : '18:00',
  end: props.event ? tomskPart(props.event.ends_at, 'time') : '20:00',
  capacity: props.event?.capacity ?? 30,
})
const room = computed(() => options.value?.rooms.find(item => item.id === form.room_id))
const error = ref('')
const pending = ref(false)
const asTomsk = (date: string, time: string) => `${date}T${time}:00+07:00`

async function submit() {
  error.value = ''
  pending.value = true
  const body = { title: form.title, description: form.description, club_id: form.club_id,
    room_id: form.room_id, starts_at: asTomsk(form.date, form.start),
    ends_at: asTomsk(form.date, form.end), capacity: form.capacity }
  try {
    const saved = props.mode === 'create'
      ? await $fetch<EventItem>('/bff/events', { method: 'POST', body })
      : await $fetch<EventItem>(`/bff/events/${props.event!.id}`, { method: 'PATCH', body })
    await navigateTo(`/events/${saved.id}`)
  } catch (cause) {
    error.value = apiErrorMessage(cause)
  } finally {
    pending.value = false
  }
}
</script>

<template>
  <form class="form form--wide" @submit.prevent="submit">
    <h1>{{ mode === 'create' ? 'Новое мероприятие' : 'Изменить мероприятие' }}</h1>
    <label class="field"><span>Название</span><input v-model.trim="form.title" required minlength="3" maxlength="200"></label>
    <label class="field"><span>Описание</span><textarea v-model.trim="form.description" rows="4" maxlength="5000" /></label>
    <div class="form__row">
      <label class="field"><span>Клуб</span><select v-model.number="form.club_id" required :disabled="mode === 'edit'"><option :value="null" disabled>Выберите клуб</option><option v-for="club in options?.clubs" :key="club.id" :value="club.id">{{ club.name }}</option></select></label>
      <label class="field"><span>Аудитория</span><select v-model.number="form.room_id" required><option :value="null" disabled>Выберите аудиторию</option><option v-for="item in options?.rooms" :key="item.id" :value="item.id">{{ item.name }} — до {{ item.capacity }} мест</option></select></label>
    </div>
    <div class="form__row">
      <label class="field"><span>Дата (Томск)</span><input v-model="form.date" type="date" required></label>
      <label class="field"><span>Начало</span><input v-model="form.start" type="time" required></label>
      <label class="field"><span>Конец</span><input v-model="form.end" type="time" required></label>
      <label class="field"><span>Мест</span><input v-model.number="form.capacity" type="number" required min="1" :max="room?.capacity ?? 1000"></label>
    </div>
    <p class="form__hint">Время указано по Томску. Проверки занятости, вместимости и интервала выполняет API.</p>
    <p v-if="error" class="form__error" role="alert">{{ error }}</p>
    <button class="button" :disabled="pending">{{ pending ? 'Сохраняем…' : 'Сохранить' }}</button>
  </form>
</template>
