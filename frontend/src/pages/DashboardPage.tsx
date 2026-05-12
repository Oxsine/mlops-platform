import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'

interface SystemStats {
  cpu_percent: number
  memory_percent: number
  memory_used_gb: number
  memory_total_gb: number
  disk_percent?: number
  disk_used_gb?: number
  disk_total_gb?: number
}

interface DashboardStats {
  projects: number
  experiments: number
  models: number
  audit_events: number
}

export default function DashboardPage() {
  const [sysStats, setSysStats] = useState<SystemStats | null>(null)
  const [dashStats, setDashStats] = useState<DashboardStats | null>(null)

  useEffect(() => {
    api.system
      .dashboard()
      .then(setDashStats)
      .catch(() =>
        setDashStats({ projects: 0, experiments: 0, models: 0, audit_events: 0 })
      )
  }, [])

  useEffect(() => {
    const fetch = () => api.system.stats().then(setSysStats).catch(() => setSysStats(null))
    fetch()
    const id = setInterval(fetch, 5000)
    return () => clearInterval(id)
  }, [])

  return (
    <div style={styles.container}>
      <h1 style={styles.title}>Dashboard</h1>

      <div style={styles.grid}>
        <div style={styles.widget}>
          <h3 style={styles.widgetTitle}>Проекты</h3>
          <div style={styles.widgetValue}>{dashStats?.projects ?? '—'}</div>
          <Link to="/projects" style={styles.widgetLink}>Перейти →</Link>
        </div>

        <div style={styles.widget}>
          <h3 style={styles.widgetTitle}>Эксперименты</h3>
          <div style={styles.widgetValue}>{dashStats?.experiments ?? '—'}</div>
        </div>

        <div style={styles.widget}>
          <h3 style={styles.widgetTitle}>Модели</h3>
          <div style={styles.widgetValue}>{dashStats?.models ?? '—'}</div>
        </div>

        <div style={styles.widget}>
          <h3 style={styles.widgetTitle}>События аудита</h3>
          <div style={styles.widgetValue}>{dashStats?.audit_events ?? '—'}</div>
          <Link to="/audit" style={styles.widgetLink}>
            Журнал →
          </Link>
        </div>

        <div style={styles.widget}>
          <h3 style={styles.widgetTitle}>CPU</h3>
          <div style={styles.widgetValue}>{sysStats ? `${sysStats.cpu_percent}%` : '—'}</div>
          <div style={styles.bar}>
            <div style={{ ...styles.barFill, width: `${sysStats?.cpu_percent ?? 0}%`, background: 'var(--accent)' }} />
          </div>
        </div>

        <div style={styles.widget}>
          <h3 style={styles.widgetTitle}>Память</h3>
          <div style={styles.widgetValue}>
            {sysStats ? `${sysStats.memory_used_gb} / ${sysStats.memory_total_gb} GB` : '—'}
          </div>
          <div style={styles.bar}>
            <div style={{ ...styles.barFill, width: `${sysStats?.memory_percent ?? 0}%`, background: 'var(--success)' }} />
          </div>
        </div>

        <div style={styles.widget}>
          <h3 style={styles.widgetTitle}>Диск</h3>
          <div style={styles.widgetValue}>
            {sysStats?.disk_used_gb != null ? `${sysStats.disk_used_gb} / ${sysStats.disk_total_gb} GB` : '—'}
          </div>
          <div style={styles.bar}>
            <div style={{ ...styles.barFill, width: `${sysStats?.disk_percent ?? 0}%`, background: 'var(--warning)' }} />
          </div>
        </div>

        <div style={styles.widget}>
          <h3 style={styles.widgetTitle}>Быстрые действия</h3>
          <div style={styles.actions}>
            <Link to="/projects" style={styles.actionBtn}>+ Новый проект</Link>
          </div>
        </div>
      </div>
    </div>
  )
}

const styles: Record<string, React.CSSProperties> = {
  container: { padding: '0.5rem 0' },
  title: { margin: '0 0 1.5rem', fontSize: '1.5rem' },
  grid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))',
    gap: '1rem',
  },
  widget: {
    padding: '1.25rem',
    background: 'var(--bg-secondary)',
    border: '1px solid var(--border)',
    borderRadius: 8,
  },
  widgetTitle: {
    margin: '0 0 0.5rem',
    fontSize: '0.9rem',
    color: 'var(--text-secondary)',
    fontWeight: 500,
  },
  widgetValue: {
    fontSize: '1.5rem',
    fontWeight: 600,
    marginBottom: '0.5rem',
  },
  widgetLink: {
    fontSize: '0.85rem',
    color: 'var(--accent)',
    textDecoration: 'none',
  },
  bar: {
    height: 6,
    background: 'var(--bg-tertiary)',
    borderRadius: 3,
    overflow: 'hidden',
    marginTop: '0.5rem',
  },
  barFill: {
    height: '100%',
    borderRadius: 3,
    transition: 'width 0.5s ease',
  },
  actions: { display: 'flex', flexDirection: 'column', gap: '0.5rem' },
  actionBtn: {
    padding: '0.5rem',
    background: 'var(--accent)',
    color: 'var(--bg-primary)',
    borderRadius: 6,
    textAlign: 'center' as const,
    textDecoration: 'none',
    fontSize: '0.9rem',
  },
}
