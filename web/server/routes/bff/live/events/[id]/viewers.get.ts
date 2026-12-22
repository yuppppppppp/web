import { proxyEventStream } from '../../../../../utils/event-stream'

export default defineEventHandler((event) => {
    const id = getRouterParam(event, 'id') ?? ''
    if (!/^\d+$/.test(id)) throw createError({ statusCode: 404 })
    return proxyEventStream(event, `/api/live/events/${id}/viewers`)
})
