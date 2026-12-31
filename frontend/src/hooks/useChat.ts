import { useState, useCallback } from 'react'
import { post } from '../lib/api'
import type { Message } from '../components/chat/MessageBubble'
import type { PendingAction } from '../components/ui/ApprovalModal'

interface ChatResponse {
  message: string
  citations?: string[]
  pending_action?: PendingAction
  error?: boolean
}

export function useChat(chaosMode: boolean) {
  const [messages, setMessages] = useState<Message[]>([])
  const [loading, setLoading] = useState(false)
  const [loadingMessage, setLoadingMessage] = useState<string | null>(null)
  const [pending, setPending] = useState<PendingAction | null>(null)
  const [sessionId] = useState(() => crypto.randomUUID())

  const send = useCallback(async (text: string) => {
    const userMsg: Message = { id: crypto.randomUUID(), role: 'user', content: text }
    setMessages((m) => [...m, userMsg])
    setLoading(true)

    try {
      const res = await post<ChatResponse>('/api/chat', {
        session_id: sessionId,
        message: text,
        chaos_mode: chaosMode,
      })

      const assistantMsg: Message = {
        id: crypto.randomUUID(),
        role: 'assistant',
        content: res.message,
        citations: res.citations,
        error: res.error,
      }
      setMessages((m) => [...m, assistantMsg])

      if (res.pending_action) setPending(res.pending_action)
    } catch (err) {
      setMessages((m) => [
        ...m,
        { id: crypto.randomUUID(), role: 'assistant', content: String(err), error: true },
      ])
    } finally {
      setLoading(false)
    }
  }, [sessionId, chaosMode])

  const confirm = useCallback(async (key: string) => {
    const isChaos503 = chaosMode && pending?.label.includes('ORD-CHAOS-503')
    const isChaosTimeout = chaosMode && pending?.label.includes('ORD-CHAOS-TIMEOUT')
    setPending(null)
    setLoading(true)
    setLoadingMessage(isChaos503 ? 'Connecting to refund service…' : isChaosTimeout ? 'Processing refund…' : null)
    const retryTimers = isChaos503
      ? [
          window.setTimeout(() => setLoadingMessage('Service unavailable — retrying (1/3)…'), 180),
          window.setTimeout(() => setLoadingMessage('Retrying connection (2/3)…'), 480),
          window.setTimeout(() => setLoadingMessage('Reconnecting to refund service…'), 900),
        ]
      : isChaosTimeout
        ? [window.setTimeout(() => setLoadingMessage('Request timed out — restoring shipment…'), 180)]
        : []
    try {
      const res = await post<ChatResponse>('/api/chat/confirm', {
        session_id: sessionId,
        idempotency_key: key,
        chaos_mode: chaosMode,
      })
      setMessages((m) => [
        ...m,
        {
          id: crypto.randomUUID(),
          role: 'assistant',
          content: res.message,
          citations: res.citations,
        },
      ])
    } catch (err) {
      setMessages((m) => [
        ...m,
        { id: crypto.randomUUID(), role: 'assistant', content: String(err), error: true },
      ])
    } finally {
      retryTimers.forEach(window.clearTimeout)
      setLoadingMessage(null)
      setLoading(false)
    }
  }, [sessionId, chaosMode, pending])

  return { messages, loading, loadingMessage, pending, send, confirm, cancelPending: () => setPending(null) }
}
