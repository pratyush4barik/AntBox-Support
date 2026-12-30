import { useEffect, useState } from 'react'
import { get } from '../lib/api'

export type Status = 'checking' | 'ok' | 'down'

export function useHealth(): Status {
  const [status, setStatus] = useState<Status>('checking')

  useEffect(() => {
    let alive = true

    async function check() {
      try {
        await get<{ status: string }>('/health')
        if (alive) setStatus('ok')
      } catch {
        if (alive) setStatus('down')
      }
    }

    check()
    const id = setInterval(check, 15_000)
    return () => {
      alive = false
      clearInterval(id)
    }
  }, [])

  return status
}
