import { FileText, MessageSquare, Package } from 'lucide-react'
import { cn } from '../../lib/cn'

const NAV = [
  { id: 'chat',     label: 'Chat',     icon: MessageSquare },
  { id: 'orders',   label: 'Orders',   icon: Package },
  { id: 'policies', label: 'Policies', icon: FileText },
]

interface Props {
  active: string
  onSelect: (id: string) => void
}

export function MobileNav({ active, onSelect }: Props) {
  return (
    <nav className="fixed bottom-0 left-0 right-0 z-30 md:hidden bg-zinc-950 border-t border-zinc-800 safe-area-pb">
      <div className="flex">
        {NAV.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => onSelect(id)}
            className={cn(
              'flex-1 flex flex-col items-center justify-center gap-1 py-3 transition-colors',
              active === id ? 'text-accent' : 'text-zinc-500 hover:text-zinc-300'
            )}
          >
            <Icon size={18} />
            <span className="text-[10px] font-medium">{label}</span>
          </button>
        ))}
      </div>
    </nav>
  )
}
