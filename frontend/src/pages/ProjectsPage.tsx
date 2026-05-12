import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { api, Project } from '../api/client'

export default function ProjectsPage() {
  const [projects, setProjects] = useState<Project[]>([])
  const [loading, setLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [search, setSearch] = useState('')

  useEffect(() => {
    api.projects.list().then(setProjects).finally(() => setLoading(false))
  }, [])

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      const p = await api.projects.create({ name, description })
      setProjects((prev) => [p, ...prev])
      setName('')
      setDescription('')
      setShowForm(false)
    } catch (err) {
      alert((err as Error).message)
    }
  }

  const handleDelete = async (e: React.MouseEvent, id: number, name: string) => {
    e.preventDefault()
    e.stopPropagation()
    if (!confirm(`Удалить проект «${name}»?`)) return
    try {
      await api.projects.delete(id)
      setProjects((prev) => prev.filter((p) => p.id !== id))
    } catch (err) {
      alert((err as Error).message)
    }
  }

  if (loading) return <div style={styles.loading}>Загрузка...</div>

  return (
    <div>
      <div style={styles.header}>
        <h1 style={styles.title}>Проекты</h1>
        <button
          style={styles.btn}
          onClick={() => setShowForm(!showForm)}
        >
          {showForm ? 'Отмена' : '+ Новый проект'}
        </button>
      </div>

      {showForm && (
        <form style={styles.form} onSubmit={handleCreate}>
          <input
            placeholder="Название"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
            style={styles.input}
          />
          <textarea
            placeholder="Описание"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            style={{ ...styles.input, minHeight: 60 }}
          />
          <button type="submit" style={styles.btnPrimary}>
            Создать
          </button>
        </form>
      )}

      <input
        type="text"
        placeholder="Поиск по названию..."
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        style={{ ...styles.input, marginBottom: '1rem', maxWidth: 300 }}
      />

      <div style={styles.grid}>
        {projects
          .filter((p) => !search.trim() || p.name.toLowerCase().includes(search.toLowerCase()))
          .map((p) => (
          <div key={p.id} style={styles.cardWrap}>
            <Link to={`/projects/${p.id}`} style={styles.card}>
              <h3 style={styles.cardTitle}>{p.name}</h3>
              {p.description && (
                <p style={styles.cardDesc}>{p.description}</p>
              )}
            </Link>
            <button
              style={styles.deleteBtn}
              onClick={(e) => handleDelete(e, p.id, p.name)}
              title="Удалить проект"
            >
              ×
            </button>
          </div>
        ))}
      </div>

      {projects.filter((p) => !search.trim() || p.name.toLowerCase().includes(search.toLowerCase())).length === 0 && !showForm && (
        <p style={styles.empty}>Нет проектов. Создайте первый.</p>
      )}
    </div>
  )
}

const styles: Record<string, React.CSSProperties> = {
  header: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' },
  title: { margin: 0, fontSize: '1.5rem' },
  btn: {
    padding: '0.5rem 1rem',
    background: 'var(--bg-tertiary)',
    border: '1px solid var(--border)',
    borderRadius: 6,
    color: 'var(--text-primary)',
  },
  btnPrimary: {
    padding: '0.5rem 1rem',
    background: 'var(--accent)',
    border: 'none',
    borderRadius: 6,
    color: 'var(--bg-primary)',
    fontWeight: 500,
  },
  form: {
    display: 'flex',
    flexDirection: 'column',
    gap: '0.75rem',
    marginBottom: '1.5rem',
    padding: '1rem',
    background: 'var(--bg-secondary)',
    borderRadius: 8,
    border: '1px solid var(--border)',
  },
  input: {
    padding: '0.5rem 0.75rem',
    background: 'var(--bg-primary)',
    border: '1px solid var(--border)',
    borderRadius: 6,
    color: 'var(--text-primary)',
  },
  grid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))',
    gap: '1rem',
  },
  cardWrap: {
    position: 'relative',
  },
  card: {
    display: 'block',
    padding: '1.25rem',
    paddingRight: '2.5rem',
    background: 'var(--bg-secondary)',
    border: '1px solid var(--border)',
    borderRadius: 8,
    textDecoration: 'none',
    color: 'inherit',
    transition: 'border-color 0.2s',
  },
  deleteBtn: {
    position: 'absolute',
    top: '0.75rem',
    right: '0.75rem',
    width: 24,
    height: 24,
    padding: 0,
    border: 'none',
    background: 'transparent',
    color: 'var(--text-secondary)',
    fontSize: '1.2rem',
    cursor: 'pointer',
    lineHeight: 1,
    borderRadius: 4,
  },
  cardTitle: { margin: '0 0 0.5rem', fontSize: '1.1rem' },
  cardDesc: { margin: 0, color: 'var(--text-secondary)', fontSize: '0.9rem' },
  empty: { color: 'var(--text-secondary)' },
  loading: { color: 'var(--text-secondary)' },
}
