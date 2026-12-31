import { useEffect, useRef, useState } from 'react'
import { ArrowRight, Package, X } from 'lucide-react'

interface Props {
  onComplete: (message: string) => void
  onCancel: () => void
}

export function GuidedOrderLookup({ onComplete, onCancel }: Props) {
  const [orderId, setOrderId] = useState('')
  const inputRef = useRef<HTMLInputElement>(null)

  useEffect(() => inputRef.current?.focus(), [])

  function submit() {
    const id = orderId.trim().toUpperCase()
    if (!id) return
    onComplete(`Can you look up order ${id} for me?`)
  }

  return (
    <div className="mx-4 mb-3 rounded-2xl bg-zinc-900 border border-zinc-700 overflow-hidden">
      <div className="flex items-center justify-between px-4 py-3 border-b border-zinc-800">
        <div className="flex items-center gap-2 text-sm font-medium text-zinc-200">
          <Package size={15} className="text-accent" />
          Look up an order
        </div>
        <button onClick={onCancel} aria-label="Close order lookup" className="text-zinc-600 hover:text-zinc-300 transition-colors">
          <X size={14} />
        </button>
      </div>
      <div className="p-4">
        <label htmlFor="lookup-order-id" className="block text-sm font-medium text-zinc-200 mb-1">
          Enter your order ID
        </label>
        <p className="text-xs text-zinc-500 mb-3">We’ll show the order status and tracking details.</p>
        <div className="flex gap-2">
          <input
            id="lookup-order-id"
            ref={inputRef}
            value={orderId}
            onChange={(e) => setOrderId(e.target.value.toUpperCase())}
            onKeyDown={(e) => e.key === 'Enter' && submit()}
            placeholder="ORD-001"
            className="flex-1 min-w-0 px-4 py-2.5 rounded-xl bg-zinc-800 border border-zinc-700 text-sm font-mono text-zinc-100 placeholder-zinc-600 focus:outline-none focus:border-zinc-500 tracking-wide"
          />
          <button
            disabled={!orderId.trim()}
            onClick={submit}
            className="flex items-center gap-1.5 px-4 py-2.5 rounded-xl bg-accent text-white text-sm font-medium hover:bg-orange-400 disabled:opacity-40 transition-colors shrink-0"
          >
            Look up <ArrowRight size={13} />
          </button>
        </div>
      </div>
    </div>
  )
}
