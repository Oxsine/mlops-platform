import { useState, useEffect } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts'
import { api, Experiment, Artifact } from '../api/client'

export default function ExperimentDetailPage() {
  const navigate = useNavigate()
  const { projectId, experimentId } = useParams<{
    projectId: string
    experimentId: string
  }>()
  const expId = Number(experimentId)
  const projId = Number(projectId)
  const [experiment, setExperiment] = useState<Experiment | null>(null)
  const [metrics, setMetrics] = useState<{ name: string; value: number; step?: number }[]>([])
  const [artifacts, setArtifacts] = useState<Artifact[]>([])
  const [loading, setLoading] = useState(true)
  const [dsName, setDsName] = useState('')
  const [dsVer, setDsVer] = useState('')
  const [savingDs, setSavingDs] = useState(false)
  const [metricName, setMetricName] = useState('')
  const [metricValue, setMetricValue] = useState('')
  const [metricStep, setMetricStep] = useState('')
  const [loggingMetric, setLoggingMetric] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [loadError, setLoadError] = useState<string | null>(null)

  const reloadMetrics = () =>
    api.experiments.getMetrics(expId).then(setMetrics)

  const reloadArtifacts = () =>
    api.artifacts.listByExperiment(expId).then(setArtifacts).catch(() => setArtifacts([]))

  useEffect(() => {
    setLoadError(null)
    if (!experimentId || Number.isNaN(expId) || expId <= 0) {
      setLoading(false)
      setExperiment(null)
      setLoadError('Неверная ссылка на эксперимент')
      return
    }
    setLoading(true)
    Promise.all([
      api.experiments.get(expId),
      api.experiments.getMetrics(expId),
      api.artifacts.listByExperiment(expId).catch(() => [] as Artifact[]),
    ])
      .then(([exp, m, art]) => {
        setExperiment(exp)
        setDsName(exp.dataset_name || '')
        setDsVer(exp.dataset_version || '')
        setMetrics(m)
        setArtifacts(art)
      })
      .catch((err) => {
        setExperiment(null)
        setLoadError((err as Error).message || 'Не удалось загрузить эксперимент')
      })
      .finally(() => setLoading(false))
  }, [expId, experimentId])

  const byName = metrics.reduce(
    (acc, m) => {
      if (!acc[m.name]) acc[m.name] = []
      acc[m.name].push({ step: m.step ?? 0, value: m.value })
      return acc
    },
    {} as Record<string, { step: number; value: number }[]>
  )

  if (loading) return <div style={styles.loading}>Загрузка...</div>
  if (loadError || !experiment) {
    return (
      <div style={styles.errorBox}>
        <p style={styles.errorText}>{loadError ?? 'Эксперимент не найден'}</p>
        <Link
          to={projId && !Number.isNaN(projId) ? `/projects/${projId}` : '/projects'}
          style={styles.backLink}
        >
          ← К проекту
        </Link>
      </div>
    )
  }

  return (
    <div>
      <div style={styles.breadcrumb}>
        <Link to="/projects">Проекты</Link>
        <span style={styles.breadcrumbSep}>/</span>
        <Link to={`/projects/${projId}`}>Проект {projId}</Link>
        <span style={styles.breadcrumbSep}>/</span>
        <span>{experiment.name}</span>
      </div>

      <div style={styles.titleRow}>
        <h1 style={styles.title}>{experiment.name}</h1>
        <button
          type="button"
          style={styles.btnDanger}
          onClick={async () => {
            if (!confirm(`Удалить эксперимент «${experiment.name}»?`)) return
            try {
              await api.experiments.delete(expId)
              navigate(`/projects/${projId}`)
            } catch (err) {
              alert((err as Error).message)
            }
          }}
        >
          Удалить эксперимент
        </button>
      </div>
      <div style={styles.meta}>
        <span
          style={{
            ...styles.badge,
            background:
              experiment.status === 'completed'
                ? 'var(--success)'
                : experiment.status === 'failed'
                ? 'var(--error)'
                : 'var(--warning)',
          }}
        >
          {experiment.status}
        </span>
        <span style={styles.date}>
          {experiment.created_at
            ? new Date(experiment.created_at).toLocaleString('ru')
            : ''}
        </span>
      </div>

      <div style={styles.section}>
        <h3>Датасет (lineage)</h3>
        <p style={styles.lineageHint}>
          Привязка эксперимента к логическому датасету и версии — для воспроизводимости и раздела диплома про
          происхождение данных.
        </p>
        <form
          style={styles.dsForm}
          onSubmit={async (e) => {
            e.preventDefault()
            if (!experiment) return
            setSavingDs(true)
            try {
              const upd = await api.experiments.update(expId, {
                dataset_name: dsName.trim() ? dsName.trim() : null,
                dataset_version: dsVer.trim() ? dsVer.trim() : null,
              })
              setExperiment(upd)
            } catch (err) {
              alert((err as Error).message)
            } finally {
              setSavingDs(false)
            }
          }}
        >
          <input
            placeholder="Имя датасета"
            value={dsName}
            onChange={(e) => setDsName(e.target.value)}
            style={styles.input}
          />
          <input
            placeholder="Версия"
            value={dsVer}
            onChange={(e) => setDsVer(e.target.value)}
            style={styles.input}
          />
          <button type="submit" style={styles.btnSave} disabled={savingDs}>
            {savingDs ? '…' : 'Сохранить'}
          </button>
        </form>
      </div>

      <div style={styles.section}>
        <h3>Залогировать метрику</h3>
        <p style={styles.lineageHint}>
          Добавить точку в историю метрик (как при обучении из ноутбука или пайплайна).
        </p>
        <form
          style={styles.dsForm}
          onSubmit={async (e) => {
            e.preventDefault()
            const v = Number(metricValue.replace(',', '.'))
            if (!metricName.trim() || Number.isNaN(v)) {
              alert('Укажите имя метрики и числовое значение')
              return
            }
            const step =
              metricStep.trim() === '' ? undefined : Number(metricStep.replace(',', '.'))
            if (metricStep.trim() !== '' && Number.isNaN(step)) {
              alert('Step должен быть числом')
              return
            }
            setLoggingMetric(true)
            try {
              await api.experiments.logMetrics(expId, [
                { name: metricName.trim(), value: v, step },
              ])
              setMetricName('')
              setMetricValue('')
              setMetricStep('')
              await reloadMetrics()
            } catch (err) {
              alert((err as Error).message)
            } finally {
              setLoggingMetric(false)
            }
          }}
        >
          <input
            placeholder="Имя (например loss)"
            value={metricName}
            onChange={(e) => setMetricName(e.target.value)}
            style={styles.input}
          />
          <input
            placeholder="Значение"
            value={metricValue}
            onChange={(e) => setMetricValue(e.target.value)}
            style={{ ...styles.input, flex: '0 1 120px' }}
          />
          <input
            placeholder="Step (опц.)"
            value={metricStep}
            onChange={(e) => setMetricStep(e.target.value)}
            style={{ ...styles.input, flex: '0 1 100px' }}
          />
          <button type="submit" style={styles.btnSave} disabled={loggingMetric}>
            {loggingMetric ? '…' : 'Записать'}
          </button>
        </form>
      </div>

      <div style={styles.section}>
        <h3>Артефакты</h3>
        <p style={styles.lineageHint}>
          Загрузка файлов (чекпоинты, отчёты). Скачивание по ссылке.
        </p>
        <div style={styles.uploadRow}>
          <input
            type="file"
            disabled={uploading}
            onChange={async (e) => {
              const f = e.target.files?.[0]
              if (!f) return
              setUploading(true)
              try {
                await api.artifacts.upload(expId, f)
                await reloadArtifacts()
                e.target.value = ''
              } catch (err) {
                alert((err as Error).message)
              } finally {
                setUploading(false)
              }
            }}
          />
          {uploading && <span style={styles.mutedSmall}>Загрузка…</span>}
        </div>
        {artifacts.length > 0 ? (
          <table style={{ ...styles.table, marginTop: '0.75rem' }}>
            <thead>
              <tr>
                <th style={styles.th}>Файл</th>
                <th style={styles.th}>Размер</th>
                <th style={styles.th} />
              </tr>
            </thead>
            <tbody>
              {artifacts.map((a) => (
                <tr key={a.id}>
                  <td>{a.name}</td>
                  <td style={styles.mono}>
                    {a.file_size != null ? `${(a.file_size / 1024).toFixed(1)} KiB` : '—'}
                  </td>
                  <td>
                    <button
                      type="button"
                      style={styles.exportBtn}
                      onClick={() =>
                        api.artifacts.download(a.id, a.name).catch((err) => alert((err as Error).message))
                      }
                    >
                      Скачать
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p style={styles.empty}>Артефактов пока нет.</p>
        )}
      </div>

      {experiment.parameters && Object.keys(experiment.parameters).length > 0 && (
        <div style={styles.section}>
          <h3>Параметры</h3>
          <pre style={styles.pre}>
            {JSON.stringify(experiment.parameters, null, 2)}
          </pre>
        </div>
      )}

      <div style={styles.section}>
        <h3>Метрики</h3>
        {Object.entries(byName).map(([name, data]) => (
          <div key={name} style={styles.chartBox}>
            <h4 style={styles.chartTitle}>{name}</h4>
            <ResponsiveContainer width="100%" height={200}>
              <LineChart
                data={data.sort((a, b) => a.step - b.step)}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                <XAxis dataKey="step" stroke="var(--text-secondary)" />
                <YAxis stroke="var(--text-secondary)" />
                <Tooltip
                  contentStyle={{
                    background: 'var(--bg-secondary)',
                    border: '1px solid var(--border)',
                  }}
                />
                <Line
                  type="monotone"
                  dataKey="value"
                  stroke="var(--accent)"
                  dot={{ r: 3 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        ))}
        {metrics.length === 0 && (
          <p style={styles.empty}>Метрики не залогированы.</p>
        )}
      </div>

      <div style={styles.section}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
          <h3 style={{ margin: 0 }}>Таблица метрик</h3>
          <div style={{ display: 'flex', gap: '0.5rem' }}>
            <button
              style={styles.exportBtn}
              onClick={() => {
                const csv = ['metric,value,step', ...metrics.map((m) => `${m.name},${m.value},${m.step ?? ''}`)].join('\n')
                const blob = new Blob([csv], { type: 'text/csv' })
                const a = document.createElement('a')
                a.href = URL.createObjectURL(blob)
                a.download = `experiment-${expId}-metrics.csv`
                a.click()
                URL.revokeObjectURL(a.href)
              }}
            >
              CSV
            </button>
            <button
              style={styles.exportBtn}
              onClick={() => {
                const blob = new Blob([JSON.stringify({ experiment_id: expId, metrics }, null, 2)], { type: 'application/json' })
                const a = document.createElement('a')
                a.href = URL.createObjectURL(blob)
                a.download = `experiment-${expId}-metrics.json`
                a.click()
                URL.revokeObjectURL(a.href)
              }}
            >
              JSON
            </button>
          </div>
        </div>
        <table style={styles.table}>
          <thead>
            <tr>
              <th style={styles.th}>Метрика</th>
              <th style={styles.th}>Значение</th>
              <th style={styles.th}>Step</th>
            </tr>
          </thead>
          <tbody>
            {metrics.map((m, i) => (
              <tr key={i}>
                <td>{m.name}</td>
                <td style={styles.mono}>{m.value.toFixed(6)}</td>
                <td>{m.step ?? '-'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

const styles: Record<string, React.CSSProperties> = {
  breadcrumb: { marginBottom: '0.5rem', color: 'var(--text-secondary)', fontSize: '0.9rem' },
  breadcrumbSep: { margin: '0 0.5rem' },
  titleRow: {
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
  uploadRow: { display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' },
  mutedSmall: { fontSize: '0.85rem', color: 'var(--text-secondary)' },
  meta: { display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1.5rem' },
  badge: {
    padding: '0.2rem 0.5rem',
    borderRadius: 4,
    fontSize: '0.8rem',
    color: 'var(--bg-primary)',
  },
  date: { color: 'var(--text-secondary)', fontSize: '0.9rem' },
  section: {
    marginBottom: '2rem',
    padding: '1rem',
    background: 'var(--bg-secondary)',
    borderRadius: 8,
    border: '1px solid var(--border)',
  },
  pre: {
    margin: 0,
    padding: '1rem',
    background: 'var(--bg-primary)',
    borderRadius: 6,
    overflow: 'auto',
    fontSize: '0.9rem',
    fontFamily: 'var(--font-mono)',
  },
  chartBox: { marginBottom: '1rem' },
  chartTitle: { margin: '0 0 0.5rem', fontSize: '1rem' },
  table: { width: '100%', borderCollapse: 'collapse' },
  th: {
    textAlign: 'left',
    padding: '0.75rem',
    borderBottom: '1px solid var(--border)',
    color: 'var(--text-secondary)',
    fontWeight: 500,
  },
  mono: { fontFamily: 'var(--font-mono)', fontSize: '0.9rem' },
  empty: { color: 'var(--text-secondary)' },
  loading: { color: 'var(--text-secondary)' },
  exportBtn: {
    padding: '0.35rem 0.75rem',
    background: 'var(--bg-tertiary)',
    border: '1px solid var(--border)',
    borderRadius: 6,
    color: 'var(--text-primary)',
    fontSize: '0.85rem',
    cursor: 'pointer',
  },
  lineageHint: {
    margin: '0 0 0.75rem',
    fontSize: '0.85rem',
    color: 'var(--text-secondary)',
  },
  dsForm: {
    display: 'flex',
    flexWrap: 'wrap',
    gap: '0.5rem',
    alignItems: 'center',
  },
  input: {
    flex: '1 1 160px',
    padding: '0.5rem 0.75rem',
    background: 'var(--bg-primary)',
    border: '1px solid var(--border)',
    borderRadius: 6,
    color: 'var(--text-primary)',
  },
  btnSave: {
    padding: '0.5rem 0.85rem',
    background: 'var(--accent)',
    border: 'none',
    borderRadius: 6,
    color: 'var(--bg-primary)',
    fontWeight: 500,
    cursor: 'pointer',
  },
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
