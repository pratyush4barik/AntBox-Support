import { useEffect, useState } from 'react'

export type Theme = 'dark' | 'light'

const THEME_KEY = 'opsledger_theme'
const LEGACY_THEME_KEY = 'antbox_theme'

function getInitial(): Theme {
  if (typeof window === 'undefined') return 'dark'
  const savedTheme = localStorage.getItem(THEME_KEY) || localStorage.getItem(LEGACY_THEME_KEY)
  if (savedTheme) localStorage.setItem(THEME_KEY, savedTheme)
  return (savedTheme as Theme) || 'dark'
}

export function useTheme() {
  const [theme, setThemeState] = useState<Theme>(getInitial)

  useEffect(() => {
    const root = document.documentElement
    root.classList.remove('dark', 'light')
    root.classList.add(theme)
    localStorage.setItem(THEME_KEY, theme)
  }, [theme])

  const toggle = () => setThemeState((t) => (t === 'dark' ? 'light' : 'dark'))

  return { theme, toggle, isDark: theme === 'dark' }
}
