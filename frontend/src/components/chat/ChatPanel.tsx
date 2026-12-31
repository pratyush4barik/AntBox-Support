import { useRef, useEffect, useState } from 'react'
import { ArrowUp, Headphones, RefreshCw } from 'lucide-react'
import { cn } from '../../lib/cn'
import { MessageBubble, type Message } from './MessageBubble'
import { WelcomeScreen } from './WelcomeScreen'
import { GuidedRefundWizard } from './GuidedRefundWizard'
import { GuidedOrderLookup } from './GuidedOrderLookup'
import { ConfirmCard } from './ConfirmCard'
import { QuickReplies } from './QuickReplies'
import type { PendingAction } from '../ui/ApprovalModal'

interface Props {
  messages: Message[]
  loading: boolean
  loadingMessage?: string | null
  pending: PendingAction | null
  chaosMode: boolean
  onSend: (text: string) => void
  onConfirm: (key: string) => void
  onCancel: () => void
  onOpenPolicy?: (docId: string) => void
}

type WizardPreset = 'defective' | undefined

export function ChatPanel({
  messages, loading, loadingMessage, pending, chaosMode, onSend, onConfirm, onCancel, onOpenPolicy,
}: Props) {
  const [input, setInput] = useState('')
  const [wizard, setWizard] = useState<{ open: boolean; preset?: WizardPreset }>({ open: false })
  const [orderLookupOpen, setOrderLookupOpen] = useState(false)
  const [confirmResolved, setConfirmResolved] = useState(false)
  const bottomRef = useRef<HTMLDivElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  const isEmpty = messages.length === 0 && !loading

  // Auto-scroll
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading, pending])

  // Reset confirm resolved when pending changes
  useEffect(() => {
    setConfirmResolved(false)
  }, [pending?.idempotency_key])

  // Auto-resize textarea
  useEffect(() => {
    const el = textareaRef.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = Math.min(el.scrollHeight, 160) + 'px'
  }, [input])

  function submit() {
    const text = input.trim()
    if (!text || loading) return
    setInput('')
    setWizard({ open: false })
    onSend(text)
  }

  function handleWizardComplete(msg: string) {
    setWizard({ open: false })
    onSend(msg)
  }

  function handleConfirm() {
    if (!pending) return
    setConfirmResolved(true)
    onConfirm(pending.idempotency_key)
  }

  function handleCancel() {
    setConfirmResolved(true)
    onCancel()
  }

  return (
    <div className="flex flex-col h-full bg-base">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto">
        {isEmpty && !wizard.open && !orderLookupOpen ? (
          <WelcomeScreen
            onSuggestion={(msg) => onSend(msg)}
            onWizard={(preset) => setWizard({ open: true, preset })}
            onOrderLookup={() => setOrderLookupOpen(true)}
          />
        ) : (
          <div className="max-w-3xl mx-auto w-full py-6 flex flex-col gap-5">
            {messages.map((m) => (
              <MessageBubble key={m.id} message={m} onOpenPolicy={onOpenPolicy} />
            ))}

            {/* Quick reply loop — appears after last assistant message */}
            {!loading && !pending && messages.length > 0 &&
              messages[messages.length - 1]?.role === 'assistant' && (
              <QuickReplies
                onSelect={(msg) => {
                  if (msg === '__refund_wizard__') { setWizard({ open: true }); return }
                  if (msg === '__order_lookup__') { setOrderLookupOpen(true); return }
                  onSend(msg)
                }}
              />
            )}

            {/* Loading indicator */}
            {loading && loadingMessage ? (
              <div className="flex gap-3 px-4" role="status" aria-live="polite">
                <div className="shrink-0 w-7 h-7 rounded-full bg-accent/20 border border-accent/30 flex items-center justify-center mt-0.5">
                  <RefreshCw size={13} className="text-accent animate-spin" />
                </div>
                <div className="flex items-center gap-2 mt-1.5">
                  <span className="text-sm text-zinc-300">{loadingMessage}</span>
                  <span className="flex gap-1" aria-hidden="true">
                    <span className="w-1 h-1 bg-accent rounded-full animate-pulse" />
                    <span className="w-1 h-1 bg-accent rounded-full animate-pulse [animation-delay:150ms]" />
                    <span className="w-1 h-1 bg-accent rounded-full animate-pulse [animation-delay:300ms]" />
                  </span>
                </div>
              </div>
            ) : loading && (
              <div className="flex gap-3 px-4">
                <div className="shrink-0 w-7 h-7 rounded-full bg-accent/20 border border-accent/30 flex items-center justify-center mt-0.5">
                  <Headphones size={13} className="text-accent" />
                </div>
                <div className="flex items-center gap-1.5 mt-1.5">
                  <span className="w-1.5 h-1.5 bg-zinc-600 rounded-full animate-bounce [animation-delay:0ms]" />
                  <span className="w-1.5 h-1.5 bg-zinc-600 rounded-full animate-bounce [animation-delay:150ms]" />
                  <span className="w-1.5 h-1.5 bg-zinc-600 rounded-full animate-bounce [animation-delay:300ms]" />
                </div>
              </div>
            )}

            {/* Inline confirmation card */}
            {pending && (
              <ConfirmCard
                action={pending}
                chaosMode={chaosMode}
                onConfirm={handleConfirm}
                onCancel={handleCancel}
                resolved={confirmResolved}
              />
            )}

            <div ref={bottomRef} />
          </div>
        )}
      </div>

      {/* Guided Refund Wizard */}
      {wizard.open && (
        <div className="max-w-3xl mx-auto w-full">
          <GuidedRefundWizard
            preset={wizard.preset}
            onComplete={handleWizardComplete}
            onCancel={() => setWizard({ open: false })}
          />
        </div>
      )}

      {orderLookupOpen && (
        <div className="max-w-3xl mx-auto w-full">
          <GuidedOrderLookup
            onComplete={(message) => {
              setOrderLookupOpen(false)
              onSend(message)
            }}
            onCancel={() => setOrderLookupOpen(false)}
          />
        </div>
      )}

      {/* Input area */}
      {!wizard.open && !orderLookupOpen && (
        <div className="max-w-3xl mx-auto w-full px-4 pb-5 pt-2">
          <div className="rainbow-glow-wrap">
          <div className="rainbow-glow-inner flex items-end gap-3 px-4 py-3">
            <textarea
              id="onboard-chat-input"
              ref={textareaRef}
              rows={1}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); submit() }
              }}
              placeholder="Message OpsLedger…"
              disabled={loading}
              className="flex-1 bg-transparent text-sm text-zinc-100 placeholder-zinc-500 resize-none focus:outline-none disabled:opacity-50 max-h-40 leading-relaxed"
            />
            <button
              onClick={submit}
              disabled={loading || !input.trim()}
              className={cn(
                'shrink-0 w-8 h-8 rounded-lg flex items-center justify-center transition-all',
                input.trim() && !loading
                  ? 'bg-accent text-white hover:bg-orange-400'
                  : 'bg-zinc-700 text-zinc-500 cursor-not-allowed'
              )}
            >
              <ArrowUp size={15} />
            </button>
          </div>
          </div>
          <p className="text-center text-[11px] text-zinc-600 mt-2">
            OpsLedger can make mistakes. Verify refund amounts before confirming.
          </p>
        </div>
      )}
    </div>
  )
}
