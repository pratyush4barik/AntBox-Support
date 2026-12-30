import { cn } from '../../lib/cn'

type Variant = 'ok' | 'warn' | 'err' | 'info' | 'neutral'

const variants: Record<Variant, string> = {
  ok:      'bg-ok/10 text-ok border-ok/20',
  warn:    'bg-warn/10 text-warn border-warn/20',
  err:     'bg-err/10 text-err border-err/20',
  info:    'bg-info/10 text-info border-info/20',
  neutral: 'bg-overlay text-text-secondary border-border',
}

interface Props {
  variant?: Variant
  children: React.ReactNode
  className?: string
}

export function Badge({ variant = 'neutral', children, className }: Props) {
  return (
    <span
      className={cn(
        'inline-flex items-center px-1.5 py-0.5 rounded text-2xs font-mono font-medium border',
        variants[variant],
        className
      )}
    >
      {children}
    </span>
  )
}
