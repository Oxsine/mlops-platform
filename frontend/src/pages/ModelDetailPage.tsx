import { useState, useEffect } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import { api, Model, ModelVersion, ModelStage, Experiment } from '../api/client'

const STAGES: ModelStage[] = ['development', 'staging', 'production', 'archived']

export default function ModelDetailPage() {
  const navigate = useNavigate()
  const { projectId, modelId } = useParams<{ projectId: string; modelId: string }>()
  const id = Number(modelId)
  const projId = Number(projectId)
  const [model, setModel] = useState<Model | null>(null)
  const [versions, setVersions] = useState<ModelVersion[]>([])
  const [experiments, setExperiments] = useState<Experiment[]>([])
  const [loading, setLoading] = useState(true)
  const [showVersionForm, setShowVersionForm] = useState(false)
  const [verExpId, setVerExpId] = useState('')
  const [verStage, setVerStage] = useState<ModelStage>('development')
  const [verMetricsJson, setVerMetricsJson] = useState('{}')
  const [verParamsJson, setVerParamsJson] = useState('')
  const [verSaving, setVerSaving] = useState(false)
  const [loadError, setLoadError] = useState<string | null>(null)

  const reloadVersions = () =>
    api.models.listVersions(id).then(setVersions)

  useEffect(() => {
    if (!projId || Number.isNaN(projId)) return
    api.experiments.list(projId, false).then(setExperiments).catch(() => setExperiments([]))
  }, [projId])

  useEffect(() => {
    setLoadError(null)
    if (!modelId || Number.isNaN(id) || id <= 0) {
      setLoading(false)
      setModel(null)
      setLoadError('Неверная ссылка на модель')
      return
    }
    setLoading(true)
    Promise.all([api.models.get(id), api.models.listVersions(id)])
      .then(([m, v]) => {
        setModel(m)
        setVersions(v)
      })
      .catch((err) => {
        setModel(null)
        setLoadError((err as Error).message || 'Не удалось загрузить модель')
      })
      .finally(() => setLoading(false))
  }, [id, modelId])

  if (loading) return <div style={styles.loading}>Загрузка...</div>
  if (loadError || !model) {
    return (
      <div style={styles.errorBox}>
        <p style={styles.errorText}>{loadError ?? 'Модель не найдена'}</p>
        <Link to={projId && !Number.isNaN(projId) ? `/projects/${projId}` : '/projects'} style={styles.backLink}>
          ← К проекту
        </Link>
      </div>
    )
  }

  return (
    <div>
      <div style={styles.breadcrumb}>
        <Link to="/projects">Проекты</Link>
        <span style={styles.sep}>/</span>
        <Link to={`/projects/${projId}`}>Проект</Link>
        <span style={styles.sep}>/</span>
        <span>{model.name}</span>
      </div>

      <div style={styles.headRow}>
        <h1 style={styles.title}>{model.name}</h1>
        <button
          type="button"
          style={styles.btnDanger}
          onClick={async () => {
            if (!confirm(`Удалить модель «${model.name}» и все версии?`)) return
            try {
              await api.models.delete(id)
              navigate(`/projects/${projId}`)
            } catch (err) {
              alert((err as Error).message)
            }
          }}
        >
          Удалить модель
        </button>
      </div>
      {model.description && <p style={styles.desc}>{model.description}</p>}

      <div style={styles.section}>
        <div style={styles.sectionHead}>
          <h3 style={styles.sectionTitle}>Версии модели</h3>
          <button type="button" style={styles.btn} onClick={() => setShowVersionForm((v) => !v)}>
            {showVersionForm ? 'Отмена' : '+ Зарегистрировать версию'}
          </button>
        </div>
        <p style={styles.hint}>
          Стадии жизненного цикла: development → staging → production (как в MLflow / корпоративных реестрах
          моделей).
        </p>

        {showVersionForm && (
          <form
            style={styles.form}
            onSubmit={async (e) => {
              e.preventDefault()
              let metrics: Record<string, number> | undefined
              try {
                const m = JSON.parse(verMetricsJson.trim() || '{}')
                if (typeof m !== 'object' || m === null || Array.isArray(m)) {
                  throw new Error('object')
                }
                metrics = m as Record<string, number>
              } catch {
                alert('Поле «Метрики (JSON)»: ожидается объект, например {"accuracy": 0.95}')
                return
              }
              let parameters: Record<string, unknown> | undefined
              if (verParamsJson.trim()) {
                try {
                  const p = JSON.parse(verParamsJson)
                  if (typeof p !== 'object' || p === null || Array.isArray(p)) throw new Error()
                  parameters = p as Record<string, unknown>
                } catch {
                  alert('Поле «Параметры (JSON)»: неверный JSON')
                  return
                }
              }
              const expOpt = verExpId.trim() === '' ? undefined : Number(verExpId)
              if (verExpId.trim() !== '' && Number.isNaN(expOpt)) {
                alert('ID эксперимента должен быть числом')
                return
              }
              setVerSaving(true)
              try {
                await api.models.createVersion(id, {
                  experiment_id: expOpt,
                  metrics,
                  parameters,
                  stage: verStage,
                })
                setShowVersionForm(false)
                setVerExpId('')
                setVerMetricsJson('{}')
                setVerParamsJson('')
                await reloadVersions()
              } catch (err) {
                alert((err as Error).message)
              } finally {
                setVerSaving(false)
              }
            }}
          >
            <label style={styles.label}>
              Эксперимент (опционально)
              <select
                style={styles.selectWide}
                value={verExpId}
                onChange={(e) => setVerExpId(e.target.value)}
              >
                <option value="">— не привязывать —</option>
                {experiments.map((ex) => (
                  <option key={ex.id} value={ex.id}>
                    #{ex.id} {ex.name}
                  </option>
                ))}
              </select>
            </label>
            <label style={styles.label}>
              Стадия новой версии
              <select
                style={styles.selectWide}
                value={verStage}
                onChange={(e) => setVerStage(e.target.value as ModelStage)}
              >
                {STAGES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </label>
            <label style={styles.label}>
              Метрики (JSON)
              <textarea
                style={styles.textarea}
                value={verMetricsJson}
                onChange={(e) => setVerMetricsJson(e.target.value)}
                rows={3}
              />
            </label>
            <label style={styles.label}>
              Параметры (JSON, опционально)
              <textarea
                style={styles.textarea}
                value={verParamsJson}
                onChange={(e) => setVerParamsJson(e.target.value)}
                rows={2}
                placeholder="{}"
              />
            </label>
            <button type="submit" style={styles.btnPrimary} disabled={verSaving}>
              {verSaving ? '…' : 'Создать версию'}
            </button>
          </form>
        )}
      </div>

      <div style={styles.tableWrap}>
        <table style={styles.table}>
          <thead>
            <tr>
              <th style={styles.th}>Версия</th>
              <th style={styles.th}>Стадия</th>
              <th style={styles.th}>Эксперимент</th>
              <th style={styles.th}>Метрики</th>
              <th style={styles.th}>Параметры</th>
              <th style={styles.th}>Дата</th>
            </tr>
          </thead>
          <tbody>
            {versions.map((v) => (
              <tr key={v.id}>
                <td style={styles.mono}>v{v.version}</td>
                <td>
                  <select
                    style={styles.select}
                    value={(v.stage as string) || 'development'}
                    onChange={async (e) => {
                      const ns = e.target.value as ModelStage
                      try {
                        const updated = await api.models.updateVersionStage(id, v.id, ns)
                        setVersions((prev) => prev.map((x) => (x.id === v.id ? updated : x)))
                      } catch (err) {
                        alert((err as Error).message)
                      }
                    }}
                  >
                    {STAGES.map((s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    ))}
                  </select>
                </td>
                <td>
                  {v.experiment_id ? (
                    <Link to={`/projects/${projId}/experiments/${v.experiment_id}`}>
                      #{v.experiment_id}
                    </Link>
                  ) : (
                    '—'
                  )}
                </td>
                <td style={styles.mono}>
                  {v.metrics && Object.keys(v.metrics).length > 0
                    ? Object.entries(v.metrics).map(([k, val]) => `${k}=${val}`).join(', ')
                    : '—'}
                </td>
                <td style={styles.mono}>
                  {v.parameters && Object.keys(v.parameters).length > 0
                    ? JSON.stringify(v.parameters)
                    : '—'}
                </td>
                <td style={styles.date}>
                  {v.created_at ? new Date(v.created_at).toLocaleString('ru') : '—'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {versions.length === 0 && <p style={styles.empty}>Нет зарегистрированных версий.</p>}
    </div>
  )
}

const styles: Record<string, React.CSSProperties> = {
  breadcrumb: { marginBottom: '0.5rem', color: 'var(--text-secondary)', fontSize: '0.9rem' },
  sep: { margin: '0 0.5rem' },
  headRow: {
    display: 'flex',
    flexWrap: 'wrap',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: '0.75rem',
    marginBottom: '0.5rem',
  },
  title: { margin: 0, fontSize: '1.5rem' },
  btnDanger: {
    padding: '0.4rem 0.75rem',
    background: 'transparent',
    border: '1px solid var(--error)',
    borderRadius: 6,
    color: 'var(--error)',
    fontSize: '0.85rem',
    cursor: 'pointer',
  },
  desc: { margin: '0 0 1rem', color: 'var(--text-secondary)' },
  section: {
    marginBottom: '1rem',
    padding: '1rem',
    background: 'var(--bg-secondary)',
    borderRadius: 8,
    border: '1px solid var(--border)',
  },
  sectionHead: {
    display: 'flex',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: '0.75rem',
    marginBottom: '0.5rem',
  },
  sectionTitle: { margin: 0, fontSize: '1.1rem' },
  btn: {
    padding: '0.4rem 0.75rem',
    background: 'var(--bg-tertiary)',
    border: '1px solid var(--border)',
    borderRadius: 6,
    color: 'var(--text-primary)',
    fontSize: '0.85rem',
    cursor: 'pointer',
  },
  btnPrimary: {
    padding: '0.5rem 1rem',
    background: 'var(--accent)',
    border: 'none',
    borderRadius: 6,
    color: 'var(--bg-primary)',
    fontWeight: 500,
    cursor: 'pointer',
    alignSelf: 'flex-start',
  },
  form: {
    display: 'flex',
    flexDirection: 'column',
    gap: '0.75rem',
    marginTop: '0.75rem',
    maxWidth: 520,
  },
  label: { display: 'flex', flexDirection: 'column', gap: '0.35rem', fontSize: '0.85rem', color: 'var(--text-secondary)' },
  textarea: {
    padding: '0.5rem 0.75rem',
    background: 'var(--bg-primary)',
    border: '1px solid var(--border)',
    borderRadius: 6,
    color: 'var(--text-primary)',
    fontFamily: 'var(--font-mono)',
    fontSize: '0.85rem',
  },
  selectWide: {
    padding: '0.4rem 0.5rem',
    background: 'var(--bg-primary)',
    border: '1px solid var(--border)',
    borderRadius: 6,
    color: 'var(--text-primary)',
  },
  hint: {
    margin: '0 0 0.75rem',
    fontSize: '0.85rem',
    color: 'var(--text-secondary)',
    maxWidth: 640,
  },
  select: {
    padding: '0.35rem 0.5rem',
    background: 'var(--bg-primary)',
    border: '1px solid var(--border)',
    borderRadius: 6,
    color: 'var(--text-primary)',
    fontSize: '0.85rem',
  },
  tableWrap: { overflowX: 'auto' },
  table: { width: '100%', borderCollapse: 'collapse' },
  th: {
    textAlign: 'left',
    padding: '0.75rem',
    borderBottom: '1px solid var(--border)',
    color: 'var(--text-secondary)',
    fontWeight: 500,
  },
  mono: { fontFamily: 'var(--font-mono)', fontSize: '0.85rem' },
  date: { color: 'var(--text-secondary)', fontSize: '0.9rem' },
  empty: { color: 'var(--text-secondary)' },
  loading: { color: 'var(--text-secondary)' },
  errorBox: {
    padding: '1.5rem',
    maxWidth: 480,
    borderRadius: 8,
    border: '1px solid var(--border)',
    background: 'var(--bg-secondary)',
  },
  errorText: { margin: 0, color: 'var(--error)', lineHeight: 1.5 },
  backLink: { display: 'inline-block', marginTop: '1rem', color: 'var(--accent)' },
}
