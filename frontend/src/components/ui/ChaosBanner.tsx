import { Zap } from 'lucide-react'

export function ChaosBanner() {
  return (
    <div className="flex items-center gap-2 px-4 py-2 bg-err/8 border-b border-err/20 shrink-0">
      <Zap size={11} className="text-err fill-err shrink-0" />
      <p className="text-xs text-err font-medium">
        Chaos Mode active —{' '}
        <span className="font-mono">ORD-CHAOS-503</span> will retry on 503,{' '}
        <span className="font-mono">ORD-CHAOS-TIMEOUT</span> will timeout with compensation
      </p>
    </div>
  )
}
