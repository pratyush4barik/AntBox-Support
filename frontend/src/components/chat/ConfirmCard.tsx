import { AlertTriangle, CheckCircle, Headphones, XCircle } from 'lucide-react'
import type { PendingAction } from '../ui/ApprovalModal'

interface Props {
  action: PendingAction
  chaosMode?: boolean
  onConfirm: () => void
  onCancel: () => void
  resolved?: boolean
}

export function ConfirmCard({ action, chaosMode, onConfirm, onCancel, resolved }: Props) {
  const amount = action.label.match(/\$[\d.]+/)?.[0] ?? ''
  const orderId = action.label.match(/ORD-[\w-]+/)?.[0] ?? ''

  if (resolved) {
    return (
      <div className="flex gap-3 px-4">
        <div className="shrink-0 w-7 h-7 rounded-full bg-green-500/20 border border-green-500/30 flex items-center justify-center mt-0.5">
          <CheckCircle size={13} className="text-green-400" />
        </div>
        <p className="text-sm text-zinc-400 self-center">Refund confirmed.</p>
      </div>
    )
  }

  return (
    <div className="flex gap-3 px-4">
      <div className="shrink-0 w-7 h-7 rounded-full bg-accent/20 border border-accent/30 flex items-center justify-center mt-0.5">
        <Headphones size={13} className="text-accent" />
      </div>

      <div className="flex-1 min-w-0">
        <p className="text-sm text-zinc-100 mb-3">
          I've verified this refund. Please confirm to process it.
        </p>

        <div className="rounded-2xl border border-zinc-700 bg-zinc-900 overflow-hidden max-w-sm">
          {chaosMode && (
            <div className="flex items-center gap-2 px-4 py-2 bg-red-500/10 border-b border-red-500/20">
              <AlertTriangle size={12} className="text-red-400 shrink-0" />
              <span className="text-xs text-red-400">Chaos Mode — may simulate a failure</span>
            </div>
          )}

          <div className="px-4 py-3 space-y-1.5">
            {orderId && (
              <div className="flex justify-between text-xs">
                <span className="text-zinc-500">Order</span>
                <span className="font-mono text-zinc-300">{orderId}</span>
              </div>
            )}
            {amount && (
              <div className="flex justify-between text-xs">
                <span className="text-zinc-500">Refund amount</span>
                <span className="font-semibold text-zinc-100">{amount}</span>
              </div>
            )}
            <div className="flex justify-between text-xs">
              <span className="text-zinc-500">Key</span>
              <span className="font-mono text-zinc-600 truncate max-w-[140px]">
                {action.idempotency_key.slice(0, 24)}…
              </span>
            </div>
          </div>

          <div className="flex border-t border-zinc-800">
            <button
              onClick={onCancel}
              className="flex-1 flex items-center justify-center gap-1.5 py-2.5 text-xs text-zinc-500 hover:text-zinc-300 hover:bg-zinc-800/50 transition-colors"
            >
              <XCircle size={13} />
              Cancel
            </button>
            <div className="w-px bg-zinc-800" />
            <button
              onClick={onConfirm}
              className="flex-1 flex items-center justify-center gap-1.5 py-2.5 text-xs text-accent hover:text-orange-300 hover:bg-accent/10 font-medium transition-colors"
            >
              <CheckCircle size={13} />
              Confirm Refund
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
