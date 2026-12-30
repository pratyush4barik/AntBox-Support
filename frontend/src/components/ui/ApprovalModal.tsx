import { AlertTriangle, Zap } from 'lucide-react'

export interface PendingAction {
  idempotency_key: string
  label: string
  detail: string
}

interface Props {
  action: PendingAction | null
  chaosMode?: boolean
  onConfirm: (key: string) => void
  onCancel: () => void
}

export function ApprovalModal({ action, chaosMode, onConfirm, onCancel }: Props) {
  if (!action) return null

  const isChaos = action.label.includes('CHAOS')

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="bg-surface border border-border rounded-lg w-full max-w-sm mx-4 shadow-2xl">
        {/* Chaos warning strip */}
        {(chaosMode || isChaos) && (
          <div className="flex items-center gap-2 px-4 py-2 bg-err/10 border-b border-err/20 rounded-t-lg">
            <Zap size={11} className="text-err fill-err shrink-0" />
            <span className="text-xs text-err font-medium">
              Chaos Mode — this action may trigger a simulated failure
            </span>
          </div>
        )}

        {/* Main content */}
        <div className="flex items-start gap-3 p-4 border-b border-border">
          <AlertTriangle
            size={16}
            className="text-warn mt-0.5 shrink-0"
          />
          <div className="min-w-0">
            <p className="text-sm font-medium text-text-primary">{action.label}</p>
            <p className="text-xs text-text-secondary mt-1 leading-relaxed">
              {action.detail}
            </p>
          </div>
        </div>

        {/* Idempotency key */}
        <div className="px-4 py-2.5 bg-overlay/50">
          <p className="text-2xs font-mono text-text-muted truncate">
            key: {action.idempotency_key}
          </p>
        </div>

        {/* Actions */}
        <div className="flex gap-2 p-3 border-t border-border">
          <button
            onClick={onCancel}
            className="flex-1 px-3 py-1.5 rounded text-xs font-medium bg-overlay text-text-secondary border border-border hover:border-zinc-600 transition-colors"
          >
            Cancel
          </button>
          <button
            onClick={() => onConfirm(action.idempotency_key)}
            className="flex-1 px-3 py-1.5 rounded text-xs font-medium bg-accent text-white hover:bg-orange-400 transition-colors"
          >
            Confirm Refund
          </button>
        </div>
      </div>
    </div>
  )
}
