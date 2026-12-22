import { Readable } from 'node:stream'
import type { H3Event } from 'h3'

export async function proxyEventStream(event: H3Event, path: string) {
    const { apiInternalUrl } = useRuntimeConfig(event)
    const controller = new AbortController()
    const response = event.node.res
    const abortUpstream = () => {
        if (!response.writableEnded) controller.abort()
    }

    response.once('close', abortUpstream)

    try {
        const upstream = await fetch(new URL(path, apiInternalUrl), {
            headers: { accept: 'text/event-stream' },
            signal: controller.signal,
        })

        response.statusCode = upstream.status
        response.statusMessage = upstream.statusText
        response.setHeader('content-type', upstream.headers.get('content-type') ?? 'text/event-stream; charset=utf-8')
        response.setHeader('cache-control', 'no-cache, no-transform')
        response.setHeader('x-accel-buffering', 'no')

        if (!upstream.body) {
            response.end()
            return
        }

        const stream = Readable.fromWeb(upstream.body as import('node:stream/web').ReadableStream<Uint8Array>)
        stream.once('error', (error) => {
            if (!response.destroyed) response.destroy(error)
        })
        stream.pipe(response)
        await new Promise<void>((resolve) => {
            stream.once('end', resolve)
            response.once('close', resolve)
        })
    } finally {
        response.removeListener('close', abortUpstream)
    }
}
