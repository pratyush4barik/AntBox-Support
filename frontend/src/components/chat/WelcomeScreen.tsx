import { Package, FileText, RefreshCw, Shield } from 'lucide-react'

const SUGGESTIONS = [
  {
    icon: RefreshCw,
    title: 'Request a refund',
    sub: 'Start a guided return',
    action: 'refund_wizard' as const,
  },
  {
    icon: Package,
    title: 'Check order status',
    sub: 'Track your delivery',
    action: 'order_lookup' as const,
  },
  {
    icon: FileText,
    title: 'Refund policy',
    sub: 'Fees, windows & exceptions',
    action: 'What is the full refund policy including restocking fees?' as const,
  },
  {
    icon: Shield,
    title: 'Defective item',
    sub: 'Report & get a full refund',
    action: 'defective_wizard' as const,
  },
]

interface Props {
  onSuggestion: (action: string) => void
  onWizard: (preset?: 'defective') => void
  onOrderLookup: () => void
}

export function WelcomeScreen({ onSuggestion, onWizard, onOrderLookup }: Props) {
  function handle(action: string) {
    if (action === 'refund_wizard') { onWizard(); return }
    if (action === 'defective_wizard') { onWizard('defective'); return }
    if (action === 'order_lookup') { onOrderLookup(); return }
    onSuggestion(action)
  }

  return (
    <div className="flex flex-col items-center justify-center h-full gap-8 px-4">
      <div className="text-center">
        <div className="w-12 h-12 rounded-2xl bg-accent/20 border border-accent/30 flex items-center justify-center mx-auto mb-4">
          <span className="text-lg font-bold text-accent">OS</span>
        </div>
        <h2 className="text-xl font-semibold text-zinc-100">OpsLedger Support</h2>
        <p className="text-sm text-zinc-500 mt-1">How can I help you today?</p>
      </div>

      <div id="onboard-suggestions" className="grid grid-cols-2 gap-3 w-full max-w-lg">
        {SUGGESTIONS.map(({ icon: Icon, title, sub, action }) => (
          <button
            key={title}
            onClick={() => handle(action)}
            className="flex items-start gap-3 p-4 rounded-xl bg-zinc-900 border border-zinc-800 hover:border-zinc-600 hover:bg-zinc-800/80 transition-all text-left group"
          >
            <Icon size={16} className="text-zinc-500 group-hover:text-zinc-300 mt-0.5 shrink-0 transition-colors" />
            <div>
              <p className="text-sm font-medium text-zinc-200">{title}</p>
              <p className="text-xs text-zinc-500 mt-0.5">{sub}</p>
            </div>
          </button>
        ))}
      </div>
    </div>
  )
}
