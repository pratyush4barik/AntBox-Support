import { useState, useRef, useEffect } from 'react'
import { ArrowRight, X } from 'lucide-react'
import { cn } from '../../lib/cn'

const REASONS = [
  { id: 'defective', label: 'Defective / Damaged', emoji: '🔧' },
  { id: 'wrong',     label: 'Wrong item received', emoji: '📦' },
  { id: 'mind',      label: 'Changed my mind',     emoji: '💭' },
  { id: 'other',     label: 'Other',               emoji: '✏️' },
]

interface Props {
  preset?: 'defective'
  onComplete: (message: string) => void
  onCancel: () => void
}

export function GuidedRefundWizard({ preset, onComplete, onCancel }: Props) {
  const [step, setStep] = useState<'reason' | 'order_id'>(preset ? 'order_id' : 'reason')
  const [reason, setReason] = useState(preset ? 'defective' : '')
  const [otherText, setOtherText] = useState('')
  const [orderId, setOrderId] = useState('')
  const orderRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    if (step === 'order_id') orderRef.current?.focus()
  }, [step])

  function handleReasonSelect(id: string) {
    setReason(id)
    if (id !== 'other') setStep('order_id')
  }

  function handleSubmit() {
    const oid = orderId.trim().toUpperCase()
    if (!oid) return
    const reasonLabel =
      reason === 'other'
        ? otherText.trim() || 'other reason'
        : REASONS.find((r) => r.id === reason)?.label ?? reason

    onComplete(
      `I'd like a refund for order ${oid}. The reason is: ${reasonLabel}.`
    )
  }

  const reasonLabel =
    reason === 'other'
      ? otherText || 'Other'
      : REASONS.find((r) => r.id === reason)?.label ?? ''

  return (
    <div className="mx-4 mb-3 rounded-2xl bg-zinc-900 border border-zinc-700 overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-zinc-800">
        <div className="flex items-center gap-2">
          <div className="flex gap-1">
            {(['reason', 'order_id'] as const).map((s, i) => (
              <span
                key={s}
                className={cn(
                  'w-1.5 h-1.5 rounded-full',
                  step === s ? 'bg-accent' : i < ['reason','order_id'].indexOf(step) ? 'bg-zinc-500' : 'bg-zinc-700'
                )}
              />
            ))}
          </div>
          <span className="text-xs text-zinc-400 font-medium">
            {step === 'reason' ? 'Step 1 of 2 — Reason' : 'Step 2 of 2 — Order ID'}
          </span>
        </div>
        <button onClick={onCancel} className="text-zinc-600 hover:text-zinc-400 transition-colors">
          <X size={14} />
        </button>
      </div>

      <div className="p-4">
        {/* Step 1: Reason */}
        {step === 'reason' && (
          <div>
            <p className="text-sm font-medium text-zinc-200 mb-3">What's the reason for your return?</p>
            <div className="grid grid-cols-2 gap-2">
              {REASONS.map(({ id, label, emoji }) => (
                <button
                  key={id}
                  onClick={() => handleReasonSelect(id)}
                  className={cn(
                    'flex items-center gap-2.5 px-3 py-2.5 rounded-xl border text-sm text-left transition-all',
                    reason === id
                      ? 'bg-accent/15 border-accent/40 text-zinc-100'
                      : 'bg-zinc-800 border-zinc-700 text-zinc-300 hover:border-zinc-500 hover:bg-zinc-700/80'
                  )}
                >
                  <span>{emoji}</span>
                  <span className="font-medium text-xs">{label}</span>
                </button>
              ))}
            </div>

            {reason === 'other' && (
              <div className="mt-3">
                <input
                  autoFocus
                  value={otherText}
                  onChange={(e) => setOtherText(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && otherText.trim() && setStep('order_id')}
                  placeholder="Describe your reason…"
                  className="w-full px-3 py-2.5 rounded-xl bg-zinc-800 border border-zinc-700 text-sm text-zinc-100 placeholder-zinc-500 focus:outline-none focus:border-zinc-500"
                />
                <button
                  disabled={!otherText.trim()}
                  onClick={() => setStep('order_id')}
                  className="mt-2 w-full py-2 rounded-xl bg-accent text-white text-sm font-medium hover:bg-orange-400 disabled:opacity-40 transition-colors"
                >
                  Continue
                </button>
              </div>
            )}
          </div>
        )}

        {/* Step 2: Order ID */}
        {step === 'order_id' && (
          <div>
            <p className="text-sm font-medium text-zinc-200 mb-1">Enter your order ID</p>
            <p className="text-xs text-zinc-500 mb-3">
              Reason: <span className="text-zinc-300">{reasonLabel}</span>
              <button
                onClick={() => setStep('reason')}
                className="ml-2 text-zinc-500 hover:text-zinc-300 underline underline-offset-2 text-xs transition-colors"
              >
                change
              </button>
            </p>

            <div className="flex gap-2">
              <input
                ref={orderRef}
                value={orderId}
                onChange={(e) => setOrderId(e.target.value.toUpperCase())}
                onKeyDown={(e) => e.key === 'Enter' && orderId.trim() && handleSubmit()}
                placeholder="ORD-001"
                className="flex-1 px-4 py-2.5 rounded-xl bg-zinc-800 border border-zinc-700 text-sm font-mono text-zinc-100 placeholder-zinc-600 focus:outline-none focus:border-zinc-500 tracking-wide"
              />
              <button
                disabled={!orderId.trim()}
                onClick={handleSubmit}
                className="flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-accent text-white text-sm font-medium hover:bg-orange-400 disabled:opacity-40 transition-colors shrink-0"
              >
                Check <ArrowRight size={13} />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
