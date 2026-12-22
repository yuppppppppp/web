import { proxyEventStream } from '../../../utils/event-stream'

export default defineEventHandler((event) => proxyEventStream(event, '/api/live/seats'))
