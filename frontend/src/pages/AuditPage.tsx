import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { api, AuditEvent } from '../api/client'

export default function AuditPage() {
  const [events, setEvents] = useState<AuditEvent[]>([])
  const [loading, setLoading] = useState(true)
  const [err, setErr] = useState<string | null>(null)

  useEffect(() => {
    api.audit
      .list(200)
      .then(setEvents)
      .catch((e) => setErr((e as Error).message))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <p style={styles.muted}>Загрузка журнала…</p>
  if (err)
    return (
      <p style={styles.err}>
        {err}{' '}
        <Link to="/login" style={styles.link}>
          Войти
        </Link>
      </p>
    )

  return (
    <div>
      <div style={styles.breadcrumb}>
        <Link to="/">Dashboard</Link>
        <span style={styles.sep}>/</span>
        <span>Аудит</span>
      </div>
      <h1 style={styles.title}>Журнал аудита</h1>
      <p style={styles.desc}>
        Неизменяемая история действий пользователей и API-ключа: создание сущностей, изменение стадий моделей,
        логирование метрик.
      </p>
      <div style={styles.tableWrap}>
        <table style={styles.table}>
          <thead>
            <tr>
              <th style={styles.th}>Время</th>
              <th style={styles.th}>Действие</th>
              <th style={styles.th}>Тип</th>
              <th style={styles.th}>ID</th>
              <th style={styles.th}>Детали</th>
            </tr>
          </thead>
          <tbody>
            {events.map((ev) => (
              <tr key={ev.id}>
                <td style={styles.date}>
                  {ev.created_at ? new Date(ev.created_at).toLocaleString('ru') : '—'}
                </td>
                <td>
                  <span style={styles.badge}>{ev.action}</span>
                </td>
                <td style={styles.mono}>{ev.entity_type}</td>
                <td style={styles.mono}>{ev.entity_id ?? '—'}</td>
                <td style={styles.details}>
                  {ev.details ? JSON.stringify(ev.details) : '—'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {events.length === 0 && <p style={styles.muted}>Записей пока нет.</p>}
    </div>
  )
}

const styles: Record<string, React.CSSProperties> = {
  breadcrumb: { marginBottom: '0.5rem', color: 'var(--text-secondary)', fontSize: '0.9rem' },
  sep: { margin: '0 0.5rem' },
  title: { margin: '0 0 0.5rem', fontSize: '1.5rem' },
  desc: { margin: '0 0 1.25rem', color: 'var(--text-secondary)', maxWidth: 720 },
  tableWrap: { overflowX: 'auto' },
  table: { width: '100%', borderCollapse: 'collapse', fontSize: '0.9rem' },
  th: {
    textAlign: 'left',
    padding: '0.65rem',
    borderBottom: '1px solid var(--border)',
    color: 'var(--text-secondary)',
    fontWeight: 500,
  },
  date: { color: 'var(--text-secondary)', whiteSpace: 'nowrap' as const },
  mono: { fontFamily: 'var(--font-mono)', fontSize: '0.85rem' },
  details: {
    fontFamily: 'var(--font-mono)',
    fontSize: '0.75rem',
    maxWidth: 420,
    wordBreak: 'break-all' as const,
  },
  badge: {
    padding: '0.15rem 0.45rem',
    borderRadius: 4,
    background: 'var(--bg-tertiary)',
    fontSize: '0.8rem',
  },
  muted: { color: 'var(--text-secondary)' },
  err: { color: 'var(--error)' },
  link: { color: 'var(--accent)' },
}
