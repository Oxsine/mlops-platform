import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import ShutdownWidget from './ShutdownWidget'

const THEME_KEY = 'mlops_theme'

interface LayoutProps {
  children: React.ReactNode
}

export default function Layout({ children }: LayoutProps) {
  const [theme, setTheme] = useState<'light' | 'dark'>(() =>
    (localStorage.getItem(THEME_KEY) as 'light' | 'dark') || 'dark'
  )

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme)
    localStorage.setItem(THEME_KEY, theme)
  }, [theme])

  const isDark = theme === 'dark'

  return (
    <div style={styles.container}>
      <header style={styles.header}>
        <Link to="/" style={styles.logo}>
          MLOps Platform
        </Link>
        <nav style={styles.nav}>
          <Link to="/">Dashboard</Link>
          <Link to="/projects">Проекты</Link>
          <Link to="/todos">Задачи</Link>
          <Link to="/audit">Аудит</Link>
          <button
            type="button"
            style={styles.themeBtn}
            onClick={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))}
            title={isDark ? 'Светлая тема' : 'Тёмная тема'}
          >
            {isDark ? '☀️' : '🌙'}
          </button>
          <ShutdownWidget />
          <Link to="/login">Вход</Link>
        </nav>
      </header>
      <main style={styles.main}>{children}</main>
    </div>
  )
}

const styles: Record<string, React.CSSProperties> = {
  container: {
    minHeight: '100vh',
    display: 'flex',
    flexDirection: 'column',
  },
  header: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: '1rem 2rem',
    background: 'var(--bg-secondary)',
    borderBottom: '1px solid var(--border)',
  },
  logo: {
    fontSize: '1.25rem',
    fontWeight: 600,
    color: 'var(--text-primary)',
    textDecoration: 'none',
  },
  nav: {
    display: 'flex',
    alignItems: 'center',
    gap: '1.5rem',
  },
  themeBtn: {
    padding: '0.25rem 0.5rem',
    background: 'transparent',
    border: '1px solid var(--border)',
    borderRadius: 6,
    fontSize: '1.1rem',
    cursor: 'pointer',
  },
  main: {
    flex: 1,
    padding: '2rem',
    maxWidth: 1400,
    margin: '0 auto',
    width: '100%',
  },
}
