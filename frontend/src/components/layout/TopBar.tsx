import { HelpCircle, Zap } from 'lucide-react'
import { cn } from '../../lib/cn'
import type { Status } from '../../hooks/useHealth'

interface Props {
  chaosMode: boolean
  onChaosToggle: () => void
  backendStatus: Status
  onTour?: () => void
}

const statusDot: Record<Status, string> = {
  checking: 'bg-warn animate-pulse',
  ok:       'bg-ok',
  down:     'bg-err',
}

const statusLabel: Record<Status, string> = {
  checking: 'Connecting…',
  ok:       'Backend connected',
  down:     'Backend offline',
}

export function TopBar({ chaosMode, onChaosToggle, backendStatus, onTour }: Props) {
  return (
    <header className="flex items-center justify-between px-4 h-12 border-b border-border bg-surface shrink-0">
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2">
          <span className="text-sm font-semibold tracking-tight text-text-primary">OpsLedger</span>
          <span className="text-2xs font-mono px-1.5 py-0.5 rounded bg-overlay text-text-muted border border-border">
            v0.1
          </span>
        </div>

        <div className="flex items-center gap-1.5" title={statusLabel[backendStatus]}>
          <span className={cn('w-1.5 h-1.5 rounded-full', statusDot[backendStatus])} />
          <span className="text-2xs text-text-muted hidden sm:block">
            {statusLabel[backendStatus]}
          </span>
        </div>
      </div>

      <div className="flex items-center gap-1.5">
        <button
          onClick={onTour}
          title="Take the tour"
          className="p-1.5 rounded-lg text-text-muted hover:text-text-secondary hover:bg-overlay transition-colors"
        >
          <HelpCircle size={15} />
        </button>

        <button
          id="onboard-chaos"
          onClick={onChaosToggle}
          className={cn(
            'flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-colors border ml-1',
            chaosMode
              ? 'bg-err/15 text-err border-err/40'
              : 'bg-overlay text-text-secondary border-border hover:border-err/30 hover:text-err'
          )}
        >
          <Zap size={12} className={chaosMode ? 'fill-err' : ''} />
          Chaos {chaosMode ? 'ON' : 'OFF'}
        </button>
      </div>
    </header>
  )
}
