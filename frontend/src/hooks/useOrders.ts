import { useState, useEffect, useCallback } from 'react'
import { get } from '../lib/api'
import type { Order } from '../components/table/OrdersTable'

export function useOrders() {
  const [orders, setOrders] = useState<Order[]>([])
  const [loading, setLoading] = useState(false)

  const refresh = useCallback(async () => {
    setLoading(true)
    try {
      const data = await get<Order[]>('/api/orders')
      setOrders(data)
    } catch {
      // silently fail — table shows stale data
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { refresh() }, [refresh])

  return { orders, loading, refresh }
}
