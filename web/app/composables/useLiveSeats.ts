import type { MaybeRefOrGetter } from 'vue'
import type { EventItem, SeatsUpdate } from '~/types/api'

export const useLiveSeats = () => useState<Record<number, SeatsUpdate>>('live-seats', () => ({}))
export const useLiveConnected = () => useState('live-connected', () => false)
export const useSeatsSnapshotReady = () => useState('live-seats-snapshot', () => false)
export const usePublishedRevision = () => useState('live-published-revision', () => 0)

export function useEventSeats(event: MaybeRefOrGetter<EventItem>) {
    const live = useLiveSeats()
    const snapshotReady = useSeatsSnapshotReady()
    return computed(() => {
        const { id, starts_at, status, free_seats, capacity } = toValue(event)
        const update = live.value[id]
        if (update) return update
        // Снимок включает все будущие опубликованные мероприятия.
        const absent = snapshotReady.value && status === 'published' && Date.parse(starts_at) > Date.now()
        return {
            event_id: id,
            free_seats: status === 'published' && !absent ? Math.max(free_seats, 0) : 0,
            status: absent ? 'unavailable' : status,
            capacity,
        }
    })
}

export function useFreeSeats(event: MaybeRefOrGetter<EventItem>) {
    const seats = useEventSeats(event)
    return computed(() => seats.value.free_seats)
}
