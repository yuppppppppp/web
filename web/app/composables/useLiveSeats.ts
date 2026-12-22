import type { MaybeRefOrGetter } from 'vue'
import type { EventItem } from '~/types/api'

export interface LiveEventState {
    free_seats: number
    status: string
}

export const useLiveSeats = () => useState<Record<number, LiveEventState>>('live-seats', () => ({}))
export const useLiveConnection = () => useState<'connecting' | 'connected' | 'disconnected'>(
    'live-connection',
    () => 'connecting',
)
export const useLiveRefreshRevision = () => useState<number>('live-refresh-revision', () => 0)

export function useFreeSeats(event: MaybeRefOrGetter<Pick<EventItem, 'id' | 'free_seats'>>) {
    const live = useLiveSeats()
    return computed(() => {
        const { id, free_seats } = toValue(event)
        return live.value[id]?.free_seats ?? free_seats
    })
}

export function useEventStatus(event: MaybeRefOrGetter<Pick<EventItem, 'id' | 'status'>>) {
    const live = useLiveSeats()
    return computed(() => {
        const { id, status } = toValue(event)
        return live.value[id]?.status ?? status
    })
}
