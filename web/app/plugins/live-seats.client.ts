import type { SeatsUpdate } from '~/types/api'

export default defineNuxtPlugin(() => {
    const live = useLiveSeats()
    const connection = useLiveConnection()
    const refreshRevision = useLiveRefreshRevision()

    onNuxtReady(() => {
        let source: EventSource | null = null
        let hiddenTimer: ReturnType<typeof setTimeout> | null = null

        const connect = () => {
            if (document.visibilityState === 'hidden' || (source && source.readyState !== EventSource.CLOSED)) return
            connection.value = 'connecting'
            source = new EventSource('/bff/live/seats')
            source.onopen = () => { connection.value = 'connected' }
            source.onerror = () => {
                connection.value = source?.readyState === EventSource.CLOSED ? 'disconnected' : 'connecting'
            }

            source.addEventListener('snapshot', (message) => {
                const items: SeatsUpdate[] = JSON.parse((message as MessageEvent).data)
                live.value = Object.fromEntries(items.map(item => [item.event_id, {
                    free_seats: item.free_seats,
                    status: item.status,
                }]))
                refreshRevision.value++
            })

            source.addEventListener('seats', (message) => {
                const item: SeatsUpdate = JSON.parse((message as MessageEvent).data)
                const old = live.value[item.event_id]
                live.value[item.event_id] = { free_seats: item.free_seats, status: item.status }
                if (!old || old.status !== item.status) refreshRevision.value++
            })
        }

        const onVisibilityChange = () => {
            if (document.visibilityState === 'hidden') {
                if (hiddenTimer) clearTimeout(hiddenTimer)
                hiddenTimer = setTimeout(() => {
                    source?.close()
                    source = null
                    connection.value = 'disconnected'
                }, 60_000)
                return
            }

            if (hiddenTimer) clearTimeout(hiddenTimer)
            hiddenTimer = null
            connect()
        }

        document.addEventListener('visibilitychange', onVisibilityChange)
        connect()

        if (import.meta.hot) {
            import.meta.hot.dispose(() => {
                document.removeEventListener('visibilitychange', onVisibilityChange)
                if (hiddenTimer) clearTimeout(hiddenTimer)
                source?.close()
                source = null
            })
        }
    })
})
