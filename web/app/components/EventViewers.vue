<script setup lang="ts">
import type { ViewersUpdate } from '~/types/api'

const activeSources = new Set<EventSource>()
if (import.meta.hot) {
  import.meta.hot.dispose(() => {
    for (const activeSource of activeSources) activeSource.close()
    activeSources.clear()
  })
}

const props = defineProps<{ eventId: number }>()
const viewers = ref<number | null>(null)
let source: EventSource | null = null
let hiddenTimer: ReturnType<typeof setTimeout> | null = null

function connect() {
  if (document.visibilityState === 'hidden' || (source && source.readyState !== EventSource.CLOSED)) return
  source = new EventSource(`/bff/live/events/${props.eventId}/viewers`)
  activeSources.add(source)
  const receive = (message: Event) => {
    const update: ViewersUpdate = JSON.parse((message as MessageEvent).data)
    viewers.value = update.viewers
  }
  source.addEventListener('snapshot', receive)
  source.addEventListener('viewers', receive)
}

function onVisibilityChange() {
  if (document.visibilityState === 'hidden') {
    if (hiddenTimer) clearTimeout(hiddenTimer)
    hiddenTimer = setTimeout(() => {
      source?.close()
      if (source) activeSources.delete(source)
      source = null
    }, 60_000)
    return
  }

  if (hiddenTimer) clearTimeout(hiddenTimer)
  hiddenTimer = null
  connect()
}

onMounted(() => {
  document.addEventListener('visibilitychange', onVisibilityChange)
  connect()
})

onBeforeUnmount(() => {
  document.removeEventListener('visibilitychange', onVisibilityChange)
  if (hiddenTimer) clearTimeout(hiddenTimer)
  if (source) activeSources.delete(source)
  source?.close()
})
</script>

<template>
  <p class="viewers" aria-live="polite">&#1057;&#1077;&#1081;&#1095;&#1072;&#1089; &#1089;&#1084;&#1086;&#1090;&#1088;&#1103;&#1090;: <span v-if="viewers !== null">{{ viewers }}</span><span v-else>&#8230;</span></p>
</template>
