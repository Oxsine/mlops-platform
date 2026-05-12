import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { api } from '../api/client'

export default function LoginPage() {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [isRegister, setIsRegister] = useState(false)
  const navigate = useNavigate()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    try {
      const res = isRegister
        ? await api.auth.register(username, password)
        : await api.auth.login(username, password)
      api.auth.setToken((res as { access_token: string }).access_token)
      navigate('/')
    } catch (err) {
      setError((err as Error).message)
    }
  }

  return (
    <div style={styles.container}>
      <div style={styles.card}>
        <h1 style={styles.title}>{isRegister ? 'Регистрация' : 'Вход'}</h1>
        {isRegister && (
          <p style={styles.formHint}>
            Только имя пользователя и пароль — <strong>без почты</strong>. Сборка UI:{' '}
            {import.meta.env.VITE_APP_BUILD_TAG ?? 'dev'}
          </p>
        )}
        <form onSubmit={handleSubmit} style={styles.form}>
          <input
            placeholder="Имя пользователя"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
            style={styles.input}
          />
          <input
            type="password"
            placeholder="Пароль (не менее 8 символов)"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            style={styles.input}
          />
          {error && <p style={styles.error}>{error}</p>}
          <button type="submit" style={styles.btn}>
            {isRegister ? 'Зарегистрироваться' : 'Войти'}
          </button>
        </form>
        <button
          type="button"
          style={styles.toggle}
          onClick={() => { setIsRegister(!isRegister); setError(''); }}
        >
          {isRegister ? 'Уже есть аккаунт? Войти' : 'Нет аккаунта? Зарегистрироваться'}
        </button>
        <Link to="/" style={styles.back}>← На главную</Link>
      </div>
    </div>
  )
}

const styles: Record<string, React.CSSProperties> = {
  container: {
    display: 'flex',
    justifyContent: 'center',
    alignItems: 'center',
    minHeight: 'calc(100vh - 200px)',
  },
  card: {
    width: '100%',
    maxWidth: 360,
    padding: '2rem',
    background: 'var(--bg-secondary)',
    border: '1px solid var(--border)',
    borderRadius: 8,
  },
  title: { margin: '0 0 1.5rem', fontSize: '1.5rem' },
  formHint: {
    margin: '0 0 1rem',
    fontSize: '0.85rem',
    color: 'var(--text-secondary)',
    lineHeight: 1.4,
  },
  form: { display: 'flex', flexDirection: 'column', gap: '0.75rem' },
  input: {
    padding: '0.75rem',
    background: 'var(--bg-primary)',
    border: '1px solid var(--border)',
    borderRadius: 6,
    color: 'var(--text-primary)',
  },
  error: { margin: 0, color: 'var(--error)', fontSize: '0.9rem' },
  btn: {
    padding: '0.75rem',
    background: 'var(--accent)',
    border: 'none',
    borderRadius: 6,
    color: 'var(--bg-primary)',
    fontWeight: 500,
    cursor: 'pointer',
  },
  toggle: {
    marginTop: '1rem',
    padding: 0,
    background: 'none',
    border: 'none',
    color: 'var(--text-secondary)',
    fontSize: '0.9rem',
    cursor: 'pointer',
  },
  back: { display: 'block', marginTop: '1rem', color: 'var(--accent)', textDecoration: 'none' },
}
