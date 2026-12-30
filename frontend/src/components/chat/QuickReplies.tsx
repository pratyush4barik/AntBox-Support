import { RefreshCw, Package, FileText, Zap } from 'lucide-react'

const OPTIONS = [
  {
    icon: RefreshCw,
    label: 'Request another refund',
    value: '__refund_wizard__',
  },
  {
    icon: Package,
    label: 'Check an order',
    value: 'Can you look up order ORD-002 for me?',
  },
  {
    icon: FileText,
    label: 'Policy question',
    value: 'What are my options if my item was defective?',
  },
  {
    icon: Zap,
    label: 'Something else',
    value: 'I need help with something else',
  },
]

interface Props {
  onSelect: (value: string) => void
}

export function QuickReplies({ onSelect }: Props) {
  return (
    <div className="px-4">
      <p className="text-xs text-zinc-600 mb-2 ml-10">What would you like to do next?</p>
      <div className="ml-10 flex flex-wrap gap-2">
        {OPTIONS.map(({ icon: Icon, label, value }) => (
          <button
            key={label}
            onClick={() => onSelect(value)}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium bg-zinc-900 border border-zinc-700 text-zinc-300 hover:border-zinc-500 hover:text-zinc-100 hover:bg-zinc-800 transition-all"
          >
            <Icon size={11} className="text-zinc-500" />
            {label}
          </button>
        ))}
      </div>
    </div>
  )
}
