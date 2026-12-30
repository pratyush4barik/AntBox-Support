import { useEffect, useState } from 'react'

export type Theme = 'dark' | 'light'

function getInitial(): Theme {
  if (typeof window === 'undefined') return 'dark'
  return (localStorage.getItem('antbox_theme') as Theme) || 'dark'
}

export function useTheme() {
  const [theme, setThemeState] = useState<Theme>(getInitial)

  useEffect(() => {
    const root = document.documentElement
    root.classList.remove('dark', 'light')
    root.classList.add(theme)
    localStorage.setItem('antbox_theme', theme)
  }, [theme])

  const toggle = () => setThemeState((t) => (t === 'dark' ? 'light' : 'dark'))

  return { theme, toggle, isDark: theme === 'dark' }
}
