import { useEffect, useState, useCallback, useRef } from 'react'
import type { AnalyticsPayload } from '../types/analytics'

const DEFAULT_STREAM_URL = (import.meta as { env?: { VITE_STREAM_URL?: string } }).env?.VITE_STREAM_URL ?? 'http://localhost:8765/stream'

export type ConnectionStatus = 'idle' | 'connecting' | 'connected' | 'disconnected' | 'error'

function isSSE(url: string): boolean {
  const u = url.trim().toLowerCase()
  return u.startsWith('http://') || u.startsWith('https://')
}

function normalizeSSEUrl(url: string): string {
  const u = url.trim()
  try {
    const parsed = new URL(u)
    if (!parsed.pathname || parsed.pathname === '/') {
      parsed.pathname = '/stream'
    }
    return parsed.toString()
  } catch {
    return u
  }
}

export function useAnalytics(streamUrl: string = DEFAULT_STREAM_URL) {
  const [data, setData] = useState<AnalyticsPayload | null>(null)
  const [status, setStatus] = useState<ConnectionStatus>(() => (streamUrl?.trim() ? 'connecting' : 'idle'))
  const [trigger, setTrigger] = useState(0)
  const ref = useRef({ runId: 0, openedRunId: null as number | null })

  const reconnect = useCallback(() => setTrigger((t) => t + 1), [])

  useEffect(() => {
    if (!streamUrl?.trim()) {
      setStatus('idle')
      return
    }
    ref.current.runId += 1
    const runId = ref.current.runId
    setStatus('connecting')

    const handleMessage = (raw: string) => {
      try {
        const payload = JSON.parse(raw) as AnalyticsPayload
        setData(payload)
      } catch {
        // ignore invalid JSON
      }
    }

    const handleOpen = () => {
      if (ref.current.runId === runId) {
        ref.current.openedRunId = runId
        setStatus('connected')
      }
    }

    const handleCloseOrError = () => {
      if (ref.current.runId === runId && ref.current.openedRunId === runId) {
        setStatus('disconnected')
      } else if (ref.current.runId === runId) {
        setStatus('error')
      }
    }

    if (isSSE(streamUrl)) {
      const url = normalizeSSEUrl(streamUrl)
      const es = new EventSource(url)

      es.onopen = () => handleOpen()
      es.onerror = () => {
        if (ref.current.runId === runId) setStatus('error')
        es.close()
      }
      es.onmessage = (event) => handleMessage(event.data)

      return () => {
        es.close()
      }
    }

    const ws = new WebSocket(streamUrl)
    ws.onopen = () => handleOpen()
    ws.onclose = () => handleCloseOrError()
    ws.onerror = () => {
      if (ref.current.runId === runId) setStatus('error')
    }
    ws.onmessage = (event) => handleMessage(event.data)

    return () => ws.close()
  }, [streamUrl, trigger])

  return { data, status, reconnect }
}
