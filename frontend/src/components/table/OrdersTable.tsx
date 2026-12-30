import { RefreshCw, Zap } from 'lucide-react'
import { Badge } from '../ui/Badge'

export interface Order {
  order_id: string
  customer_name: string
  amount: number
  status: string
  refund_status: string | null
  created_at: string
}

type Variant = 'ok' | 'warn' | 'err' | 'info' | 'neutral'

function statusVariant(s: string): Variant {
  if (s === 'delivered') return 'ok'
  if (s === 'shipped' || s === 'in_transit') return 'info'
  if (s === 'cancelled' || s === 'failed') return 'err'
  if (s === 'processing') return 'warn'
  return 'neutral'
}

function refundVariant(s: string): Variant {
  if (s === 'issued') return 'ok'
  if (s === 'pending') return 'warn'
  if (s === 'failed') return 'err'
  return 'neutral'
}

function isChaosOrder(id: string) {
  return id.startsWith('ORD-CHAOS')
}

function formatDate(dt: string) {
  if (!dt) return '—'
  const d = new Date(dt)
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: '2-digit' })
}

interface Props {
  orders: Order[]
  loading?: boolean
  onRefresh?: () => void
}

export function OrdersTable({ orders, loading, onRefresh }: Props) {
  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-2.5 border-b border-border shrink-0">
        <span className="text-xs font-medium text-text-secondary">
          Orders & Refunds
          {orders.length > 0 && (
            <span className="ml-2 font-mono text-text-muted">{orders.length}</span>
          )}
        </span>
        <button
          onClick={onRefresh}
          disabled={loading}
          className="p-1 rounded text-text-muted hover:text-text-secondary hover:bg-overlay transition-colors disabled:opacity-40"
          title="Refresh"
        >
          <RefreshCw size={12} className={loading ? 'animate-spin' : ''} />
        </button>
      </div>

      {/* Table */}
      <div className="overflow-y-auto flex-1">
        <table className="w-full text-xs">
          <thead className="sticky top-0 bg-surface z-10">
            <tr className="border-b border-border">
              {['Order', 'Customer', 'Amount', 'Date', 'Status', 'Refund'].map((h) => (
                <th
                  key={h}
                  className="text-left px-3 py-2 text-text-muted font-medium whitespace-nowrap"
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>

          <tbody>
            {orders.map((o) => {
              const chaos = isChaosOrder(o.order_id)
              return (
                <tr
                  key={o.order_id}
                  className={`border-b border-border/40 transition-colors ${
                    chaos
                      ? 'bg-err/5 hover:bg-err/8'
                      : 'hover:bg-overlay/60'
                  }`}
                >
                  <td className="px-3 py-2.5">
                    <div className="flex items-center gap-1">
                      {chaos && (
                        <span title="Chaos order">
                          <Zap size={10} className="text-err shrink-0" />
                        </span>
                      )}
                      <span className="font-mono text-text-secondary truncate max-w-[100px]">
                        {o.order_id}
                      </span>
                    </div>
                  </td>
                  <td className="px-3 py-2.5 text-text-primary truncate max-w-[80px]">
                    {o.customer_name.split(' ')[0]}
                  </td>
                  <td className="px-3 py-2.5 font-mono text-text-primary whitespace-nowrap">
                    ${o.amount.toFixed(2)}
                  </td>
                  <td className="px-3 py-2.5 text-zinc-500 whitespace-nowrap">
                    {formatDate(o.created_at)}
                  </td>
                  <td className="px-3 py-2.5">
                    <Badge variant={statusVariant(o.status)}>{o.status}</Badge>
                  </td>
                  <td className="px-3 py-2.5">
                    {o.refund_status ? (
                      <Badge variant={refundVariant(o.refund_status)}>
                        {o.refund_status}
                      </Badge>
                    ) : (
                      <span className="text-text-muted">—</span>
                    )}
                  </td>
                </tr>
              )
            })}

            {orders.length === 0 && (
              <tr>
                <td colSpan={6} className="px-4 py-10 text-center text-text-muted text-xs">
                  {loading ? 'Loading orders…' : 'No orders loaded'}
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
