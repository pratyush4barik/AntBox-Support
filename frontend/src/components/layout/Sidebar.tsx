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

export function Sidebar({ active, onSelect }: Props) {
  return (
    <aside className="hidden md:flex flex-col w-14 shrink-0 border-r border-border bg-surface">
      {/* Logo mark */}
      <div className="flex items-center justify-center h-12 border-b border-border">
        <div className="w-6 h-6 rounded bg-accent/20 flex items-center justify-center">
          <span className="text-2xs font-mono font-bold text-accent">OS</span>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex flex-col gap-1 p-2 mt-1 flex-1">
        {NAV.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            id={`onboard-nav-${id}`}
            onClick={() => onSelect(id)}
            title={label}
            aria-label={label}
            className={cn(
              'relative flex items-center justify-center w-full h-9 rounded transition-colors group',
              active === id
                ? 'bg-accent/15 text-accent'
                : 'text-text-muted hover:text-text-secondary hover:bg-overlay'
            )}
          >
            <Icon size={15} />

            {/* Active indicator */}
            {active === id && (
              <span className="absolute left-0 top-1/2 -translate-y-1/2 w-0.5 h-4 bg-accent rounded-r" />
            )}

            {/* Tooltip */}
            <span className="pointer-events-none absolute left-full ml-2 px-2 py-1 rounded bg-overlay border border-border text-2xs text-text-secondary whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity z-50">
              {label}
            </span>
          </button>
        ))}
      </nav>
    </aside>
  )
}
