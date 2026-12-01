import type { SeatsUpdate } from '~/types/api'

export default defineNuxtPlugin(() => {
    const live = useLiveSeats()
    const connected = useLiveConnected()
    const snapshotReady = useSeatsSnapshotReady()
    const publishedRevision = usePublishedRevision()

    onNuxtReady(() => {
        visibleEventSource('/bff/live/seats', (source) => {
            source.addEventListener('snapshot', (message) => {
                const items: SeatsUpdate[] = JSON.parse(message.data)
                const snapshot = Object.fromEntries(items.map(item => [item.event_id, item]))
                const wasPublished = Object.values(live.value).filter(item => item.status === 'published')
                if (snapshotReady.value && (wasPublished.length !== items.length
                    || wasPublished.some(item => !snapshot[item.event_id]))) {
                    publishedRevision.value++
                }
                live.value = snapshot
                snapshotReady.value = true
            })

            source.addEventListener('seats', (message) => {
                const item: SeatsUpdate = JSON.parse(message.data)
                const wasPublished = live.value[item.event_id]?.status === 'published'
                live.value = { ...live.value, [item.event_id]: item }
                if (wasPublished !== (item.status === 'published')) publishedRevision.value++
            })
        }, (open) => {
            connected.value = open
        })
    })
})
