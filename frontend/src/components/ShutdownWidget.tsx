import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'

export default function ShutdownWidget() {
  const [open, setOpen] = useState(false)
  const [info, setInfo] = useState<{
    server_shutdown_enabled: boolean
    cli_docker_compose: string
    cli_make: string
  } | null>(null)
  const [loading, setLoading] = useState(false)
  const [serverMsg, setServerMsg] = useState<string | null>(null)
  const [serverErr, setServerErr] = useState<string | null>(null)

  useEffect(() => {
    if (!open) return
    setServerMsg(null)
    setServerErr(null)
    api.system
      .shutdownInfo()
      .then(setInfo)
      .catch(() =>
        setInfo({
          server_shutdown_enabled: false,
          cli_docker_compose: 'docker compose down',
          cli_make: 'make down',
        })
      )
  }, [open])

  const copy = (text: string) => {
    void navigator.clipboard.writeText(text)
  }

  const runServerShutdown = async () => {
    setLoading(true)
    setServerErr(null)
    setServerMsg(null)
    try {
      const r = await api.system.shutdown()
      setServerMsg(r.message)
    } catch (e) {
      setServerErr((e as Error).message)
    } finally {
      setLoading(false)
    }
  }

  const hasServer = info?.server_shutdown_enabled

  return (
    <>
      <button
        type="button"
        style={styles.trigger}
        onClick={() => setOpen(true)}
        title="Остановить приложение (Docker)"
      >
        ⏻
      </button>
      {open && (
        <div style={styles.overlay} role="dialog" aria-modal="true" aria-labelledby="shutdown-title">
          <div style={styles.modal}>
            <h2 id="shutdown-title" style={styles.h2}>
              Остановка приложения
            </h2>

            {hasServer ? (
              <>
                <p style={styles.p}>
                  Остановить все сервисы этого стека (БД, API, интерфейс, Jupyter) можно{' '}
                  <strong>кнопкой ниже</strong> — то же, что <code style={styles.inlineCode}>docker compose down</code>{' '}
                  на машине с Docker. Нужна <strong>авторизация</strong> в приложении.
                </p>
                <button
                  type="button"
                  style={{
                    ...styles.dangerBtnLarge,
                    ...(loading ? { opacity: 0.7, cursor: 'not-allowed' } : {}),
                  }}
                  disabled={loading}
                  onClick={() => void runServerShutdown()}
                >
                  {loading ? 'Отправка…' : 'Остановить все сервисы'}
                </button>
                {serverMsg && <p style={styles.ok}>{serverMsg}</p>}
                {serverErr && (
                  <p style={styles.err}>
                    {serverErr}
                    {serverErr.includes('авторизац') || serverErr.includes('401') ? (
                      <>
                        {' '}
                        <Link to="/login" style={styles.inlineLink}>
                          Войти
                        </Link>
                      </>
                    ) : null}
                  </p>
                )}
                <p style={styles.warn}>
                  Доступ к Docker через API — только для доверенной локальной среды. После остановки страница
                  перестанет отвечать.
                </p>
                <details style={styles.details}>
                  <summary style={styles.summary}>Команды для терминала (если кнопка недоступна)</summary>
                  <div style={styles.block}>
                    <span style={styles.label}>Docker Compose</span>
                    <code style={styles.code}>{info?.cli_docker_compose ?? 'docker compose down'}</code>
                    <button
                      type="button"
                      style={styles.copyBtn}
                      onClick={() => copy(info?.cli_docker_compose ?? 'docker compose down')}
                    >
                      Копировать
                    </button>
                  </div>
                  <div style={styles.block}>
                    <span style={styles.label}>Makefile</span>
                    <code style={styles.code}>{info?.cli_make ?? 'make down'}</code>
                    <button type="button" style={styles.copyBtn} onClick={() => copy(info?.cli_make ?? 'make down')}>
                      Копировать
                    </button>
                  </div>
                </details>
              </>
            ) : (
              <>
                <p style={styles.p}>
                  Полная остановка выполняется <strong>в терминале</strong> в каталоге проекта на машине с Docker.
                </p>
                <div style={styles.block}>
                  <span style={styles.label}>Docker Compose</span>
                  <code style={styles.code}>{info?.cli_docker_compose ?? 'docker compose down'}</code>
                  <button
                    type="button"
                    style={styles.copyBtn}
                    onClick={() => copy(info?.cli_docker_compose ?? 'docker compose down')}
                  >
                    Копировать
                  </button>
                </div>
                <div style={styles.block}>
                  <span style={styles.label}>Makefile</span>
                  <code style={styles.code}>{info?.cli_make ?? 'make down'}</code>
                  <button type="button" style={styles.copyBtn} onClick={() => copy(info?.cli_make ?? 'make down')}>
                    Копировать
                  </button>
                </div>
              </>
            )}

            <p style={styles.hint}>
              После остановки снова запустите: <code style={styles.inlineCode}>./start.sh</code> или{' '}
              <code style={styles.inlineCode}>make up</code>.
            </p>
            <button type="button" style={styles.closeBtn} onClick={() => setOpen(false)}>
              Закрыть
            </button>
          </div>
        </div>
      )}
    </>
  )
}

const styles: Record<string, React.CSSProperties> = {
  trigger: {
    padding: '0.25rem 0.55rem',
    background: 'transparent',
    border: '1px solid var(--border)',
    borderRadius: 6,
    fontSize: '1.05rem',
    lineHeight: 1,
    cursor: 'pointer',
    color: 'var(--text-secondary)',
  },
  overlay: {
    position: 'fixed',
    inset: 0,
    background: 'rgba(0,0,0,0.45)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 1000,
    padding: '1rem',
  },
  modal: {
    background: 'var(--bg-secondary)',
    border: '1px solid var(--border)',
    borderRadius: 10,
    padding: '1.5rem',
    maxWidth: 440,
    width: '100%',
    boxShadow: '0 8px 32px rgba(0,0,0,0.35)',
  },
  h2: { margin: '0 0 0.75rem', fontSize: '1.2rem' },
  p: { margin: '0 0 0.75rem', fontSize: '0.9rem', color: 'var(--text-secondary)', lineHeight: 1.45 },
  block: {
    marginBottom: '0.75rem',
    display: 'flex',
    flexDirection: 'column',
    gap: '0.35rem',
  },
  label: {
    fontSize: '0.75rem',
    textTransform: 'uppercase',
    letterSpacing: '0.04em',
    color: 'var(--text-secondary)',
  },
  code: {
    display: 'block',
    padding: '0.5rem 0.65rem',
    background: 'var(--bg-primary)',
    borderRadius: 6,
    fontSize: '0.85rem',
    wordBreak: 'break-all',
  },
  inlineCode: { fontSize: '0.85em' },
  copyBtn: {
    alignSelf: 'flex-start',
    padding: '0.35rem 0.75rem',
    fontSize: '0.85rem',
    background: 'var(--bg-primary)',
    border: '1px solid var(--border)',
    borderRadius: 6,
    color: 'var(--accent)',
    cursor: 'pointer',
  },
  hint: { margin: '0.75rem 0 0', fontSize: '0.85rem', color: 'var(--text-secondary)' },
  warn: {
    margin: '0.75rem 0 0',
    fontSize: '0.8rem',
    color: 'var(--text-secondary)',
    lineHeight: 1.4,
  },
  details: { marginTop: '0.75rem' },
  summary: { cursor: 'pointer', fontSize: '0.85rem', color: 'var(--accent)' },
  dangerBtnLarge: {
    marginTop: '0.25rem',
    padding: '0.65rem 1rem',
    width: '100%',
    fontSize: '0.95rem',
    background: 'var(--error, #c44)',
    border: 'none',
    borderRadius: 8,
    color: '#fff',
    cursor: 'pointer',
    fontWeight: 600,
  },
  ok: { margin: '0.75rem 0 0', fontSize: '0.85rem', color: 'var(--accent)' },
  err: { margin: '0.5rem 0 0', fontSize: '0.85rem', color: 'var(--error)' },
  inlineLink: { color: 'var(--accent)' },
  closeBtn: {
    marginTop: '1rem',
    padding: '0.5rem 1rem',
    width: '100%',
    background: 'transparent',
    border: '1px solid var(--border)',
    borderRadius: 6,
    color: 'var(--text-primary)',
    cursor: 'pointer',
  },
}
