import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, Project, Todo } from '../api/client'

function todoIsOverdue(t: Todo): boolean {
  if (t.completed || !t.deadline) return false
  return new Date(t.deadline).getTime() < Date.now()
}

export default function TodosPage() {
  const [projects, setProjects] = useState<Project[]>([])
  const [todos, setTodos] = useState<Todo[]>([])
  const [loading, setLoading] = useState(true)
  const [err, setErr] = useState<string | null>(null)
  const [showCreateForm, setShowCreateForm] = useState(false)
  const [creating, setCreating] = useState(false)
  const [projectId, setProjectId] = useState<number | ''>('')
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [deadline, setDeadline] = useState('')

  useEffect(() => {
    setErr(null)
    Promise.all([api.projects.list(), api.todos.list()])
      .then(([p, t]) => {
        setProjects(p)
        setTodos(t)
      })
      .catch((e) => setErr((e as Error).message))
      .finally(() => setLoading(false))
  }, [])

  const nameByProjectId = Object.fromEntries(projects.map((x) => [x.id, x.name]))

  const resetForm = () => {
    setProjectId('')
    setTitle('')
    setDescription('')
    setDeadline('')
    setShowCreateForm(false)
  }

  const handleCreateTodo = async (e: React.FormEvent) => {
    e.preventDefault()
    if (projectId === '') {
      setErr('Выберите проект для задачи.')
      return
    }
    setCreating(true)
    setErr(null)
    try {
      const created = await api.todos.create({
        project_id: projectId,
        title: title.trim(),
        description: description.trim() || undefined,
        deadline: deadline ? new Date(deadline).toISOString() : undefined,
      })
      setTodos((prev) => [created, ...prev])
      resetForm()
    } catch (e) {
      setErr((e as Error).message)
    } finally {
      setCreating(false)
    }
  }

  if (loading) {
    return <p style={{ color: 'var(--text-secondary)' }}>Загрузка…</p>
  }
  if (err) {
    return <p style={{ color: 'var(--error)' }}>{err}</p>
  }

  const sorted = [...todos].sort((a, b) => {
    const da = a.deadline ? new Date(a.deadline).getTime() : Infinity
    const db = b.deadline ? new Date(b.deadline).getTime() : Infinity
    return da - db || a.id - b.id
  })

  return (
    <div>
      <h1 style={{ marginTop: 0 }}>Все задачи</h1>
      <p style={{ color: 'var(--text-secondary)', marginBottom: '1.25rem' }}>
        Сводка по проектам. Управление — в карточке проекта, вкладка «Задачи».
      </p>
      <div style={{ marginBottom: '1rem' }}>
        <button
          type="button"
          style={{
            padding: '0.5rem 1rem',
            background: 'var(--bg-tertiary)',
            border: '1px solid var(--border)',
            borderRadius: 6,
            color: 'var(--text-primary)',
            cursor: 'pointer',
          }}
          onClick={() => {
            if (showCreateForm) resetForm()
            else setShowCreateForm(true)
          }}
        >
          {showCreateForm ? 'Отмена' : '+ Новая задача'}
        </button>
      </div>
      {showCreateForm && (
        <form onSubmit={handleCreateTodo} style={{ marginBottom: '1.25rem', maxWidth: 560 }}>
          <div style={{ display: 'grid', gap: '0.6rem' }}>
            <select
              value={projectId}
              onChange={(e) => setProjectId(e.target.value ? Number(e.target.value) : '')}
              required
              style={{
                padding: '0.5rem 0.75rem',
                background: 'var(--bg-primary)',
                border: '1px solid var(--border)',
                borderRadius: 6,
                color: 'var(--text-primary)',
              }}
            >
              <option value="">Выберите проект</option>
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
            <input
              placeholder="Заголовок задачи"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
              style={{
                padding: '0.5rem 0.75rem',
                background: 'var(--bg-primary)',
                border: '1px solid var(--border)',
                borderRadius: 6,
                color: 'var(--text-primary)',
              }}
            />
            <textarea
              placeholder="Описание (опционально)"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              style={{
                minHeight: 80,
                padding: '0.5rem 0.75rem',
                background: 'var(--bg-primary)',
                border: '1px solid var(--border)',
                borderRadius: 6,
                color: 'var(--text-primary)',
              }}
            />
            <label style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
              Дедлайн (опционально)
              <input
                type="datetime-local"
                value={deadline}
                onChange={(e) => setDeadline(e.target.value)}
                style={{
                  display: 'block',
                  marginTop: 6,
                  padding: '0.5rem 0.75rem',
                  background: 'var(--bg-primary)',
                  border: '1px solid var(--border)',
                  borderRadius: 6,
                  color: 'var(--text-primary)',
                  maxWidth: 280,
                }}
              />
            </label>
            <div>
              <button
                type="submit"
                disabled={creating}
                style={{
                  padding: '0.5rem 1rem',
                  background: 'var(--accent)',
                  border: 'none',
                  borderRadius: 6,
                  color: 'var(--bg-primary)',
                  fontWeight: 500,
                  cursor: creating ? 'not-allowed' : 'pointer',
                  opacity: creating ? 0.7 : 1,
                }}
              >
                {creating ? 'Создание…' : 'Создать задачу'}
              </button>
            </div>
          </div>
        </form>
      )}
      <div style={{ overflowX: 'auto' }}>
        <table
          style={{
            width: '100%',
            borderCollapse: 'collapse',
            fontSize: '0.95rem',
          }}
        >
          <thead>
            <tr style={{ borderBottom: '1px solid var(--border)', textAlign: 'left' }}>
              <th style={{ padding: '0.5rem 0.75rem' }}>Проект</th>
              <th style={{ padding: '0.5rem 0.75rem' }}>Задача</th>
              <th style={{ padding: '0.5rem 0.75rem' }}>Дедлайн</th>
              <th style={{ padding: '0.5rem 0.75rem' }}>Статус</th>
              <th style={{ padding: '0.5rem 0.75rem' }}>Obsidian</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((t) => (
              <tr key={t.id} style={{ borderBottom: '1px solid var(--border)' }}>
                <td style={{ padding: '0.5rem 0.75rem' }}>
                  <Link to={`/projects/${t.project_id}`} style={{ color: 'var(--accent)' }}>
                    {nameByProjectId[t.project_id] ?? `Проект #${t.project_id}`}
                  </Link>
                </td>
                <td style={{ padding: '0.5rem 0.75rem' }}>
                  <span style={t.completed ? { textDecoration: 'line-through', color: 'var(--text-secondary)' } : undefined}>
                    {t.title}
                  </span>
                </td>
                <td
                  style={{
                    padding: '0.5rem 0.75rem',
                    ...(todoIsOverdue(t) ? { color: 'var(--error)', fontWeight: 600 } : {}),
                  }}
                >
                  {t.deadline ? new Date(t.deadline).toLocaleString('ru') : '—'}
                </td>
                <td style={{ padding: '0.5rem 0.75rem' }}>{t.completed ? 'Готово' : 'Открыта'}</td>
                <td style={{ padding: '0.5rem 0.75rem' }}>
                  {t.obsidian_open_url ? (
                    <a href={t.obsidian_open_url} style={{ color: 'var(--accent)' }}>
                      Открыть
                    </a>
                  ) : (
                    '—'
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {sorted.length === 0 && (
        <p style={{ color: 'var(--text-secondary)', marginTop: '1rem' }}>Задач пока нет.</p>
      )}
    </div>
  )
}
