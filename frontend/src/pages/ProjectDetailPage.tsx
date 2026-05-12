import { useState, useEffect, useCallback } from 'react'
import { useParams, Link } from 'react-router-dom'
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts'
import { api, Project, Experiment, Model, ExperimentCompareResult, Todo } from '../api/client'

function isoToDatetimeLocalValue(iso: string | null | undefined): string {
  if (!iso) return ''
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return ''
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function todoIsOverdue(t: Todo): boolean {
  if (t.completed || !t.deadline) return false
  return new Date(t.deadline).getTime() < Date.now()
}

export default function ProjectDetailPage() {
  const { projectId } = useParams<{ projectId: string }>()
  const id = Number(projectId)
  const [project, setProject] = useState<Project | null>(null)
  const [experiments, setExperiments] = useState<Experiment[]>([])
  const [models, setModels] = useState<Model[]>([])
  const [loading, setLoading] = useState(true)
  const [loadingLogs, setLoadingLogs] = useState<{ step: string; done: boolean; ts?: number }[]>([])
  const [compareIds, setCompareIds] = useState<number[]>([])
  const [compareExpsWithMetrics, setCompareExpsWithMetrics] = useState<Experiment[]>([])
  const [tab, setTab] = useState<'experiments' | 'models' | 'todos'>('experiments')
  const [expPage, setExpPage] = useState(0)
  const [modelPage, setModelPage] = useState(0)
  const PAGE_SIZE = 10
  const [showExpForm, setShowExpForm] = useState(false)
  const [expName, setExpName] = useState('')
  const [expDatasetName, setExpDatasetName] = useState('')
  const [expDatasetVersion, setExpDatasetVersion] = useState('')
  const [compareApiResult, setCompareApiResult] = useState<ExperimentCompareResult | null>(null)
  const [showModelForm, setShowModelForm] = useState(false)
  const [modelName, setModelName] = useState('')
  const [modelDesc, setModelDesc] = useState('')
  const [showEditProject, setShowEditProject] = useState(false)
  const [edProjectName, setEdProjectName] = useState('')
  const [edProjectDesc, setEdProjectDesc] = useState('')
  const [savingProject, setSavingProject] = useState(false)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [todos, setTodos] = useState<Todo[]>([])
  const [vaultEnabled, setVaultEnabled] = useState(false)
  const [showTodoForm, setShowTodoForm] = useState(false)
  const [todoTitle, setTodoTitle] = useState('')
  const [todoDesc, setTodoDesc] = useState('')
  const [todoDeadline, setTodoDeadline] = useState('')
  const [editingTodo, setEditingTodo] = useState<Todo | null>(null)
  const [syncingVault, setSyncingVault] = useState(false)

  useEffect(() => {
    setExpPage(0)
    setModelPage(0)
  }, [id])

  useEffect(() => {
    setLoadError(null)
    if (!projectId || Number.isNaN(id) || id <= 0) {
      setLoading(false)
      setProject(null)
      setLoadError('Неверная ссылка на проект')
      return
    }
    setLoading(true)
    const steps = [
      { step: 'Загрузка проекта...', done: false },
      { step: 'Загрузка экспериментов...', done: false },
      { step: 'Загрузка моделей...', done: false },
      { step: 'Загрузка задач...', done: false },
    ]
    setLoadingLogs(steps)

    const addLog = (idx: number) => {
      setLoadingLogs((prev) =>
        prev.map((s, i) => (i === idx ? { ...s, done: true, ts: Date.now() } : s))
      )
    }

    const pProject = api.projects.get(id).then((p) => {
      addLog(0)
      return p
    })
    const pExps = api.experiments.list(id, false).then((exps) => {
      addLog(1)
      return exps
    })
    const pModels = api.models.list(id).then((m) => {
      addLog(2)
      return m
    })
    const pTodos = api.todos.list({ project_id: id }).then((t) => {
      addLog(3)
      return t
    })
    const pDash = api.system.dashboard().then((d) => d)

    Promise.all([pProject, pExps, pModels, pTodos, pDash])
      .then(([p, exps, m, t, dash]) => {
        setProject(p)
        setExperiments(exps)
        setModels(m)
        setTodos(t)
        setVaultEnabled(Boolean(dash.obsidian_vault_enabled))
      })
      .catch((err) => {
        console.error('Load error:', err)
        setProject(null)
        setExperiments([])
        setModels([])
        setTodos([])
        setLoadError((err as Error).message || 'Не удалось загрузить проект')
      })
      .finally(() => setLoading(false))
  }, [id, projectId])

  useEffect(() => {
    if (compareIds.length === 0) {
      setCompareExpsWithMetrics([])
      setCompareApiResult(null)
      return
    }
    Promise.all(compareIds.map((expId) => api.experiments.get(expId))).then(setCompareExpsWithMetrics)
  }, [compareIds])

  useEffect(() => {
    if (compareIds.length < 2) {
      setCompareApiResult(null)
      return
    }
    api.experiments
      .compare(compareIds)
      .then(setCompareApiResult)
      .catch(() => setCompareApiResult(null))
  }, [compareIds])

  const handleCreateModel = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!id) return
    try {
      const m = await api.models.create({
        project_id: id,
        name: modelName,
        description: modelDesc || undefined,
      })
      setModels((prev) => [m, ...prev])
      setModelName('')
      setModelDesc('')
      setShowModelForm(false)
    } catch (err) {
      alert((err as Error).message)
    }
  }

  const handleUpdateProject = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!id) return
    setSavingProject(true)
    try {
      const p = await api.projects.update(id, {
        name: edProjectName.trim(),
        description: edProjectDesc.trim() || undefined,
      })
      setProject(p)
      setShowEditProject(false)
    } catch (err) {
      alert((err as Error).message)
    } finally {
      setSavingProject(false)
    }
  }

  const handleDeleteExperiment = async (exp: Experiment) => {
    if (!confirm(`Удалить эксперимент «${exp.name}»?`)) return
    try {
      await api.experiments.delete(exp.id)
      setExperiments((prev) => prev.filter((x) => x.id !== exp.id))
      setCompareIds((prev) => prev.filter((x) => x !== exp.id))
    } catch (err) {
      alert((err as Error).message)
    }
  }

  const handleCreateExperiment = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!id) return
    try {
      const exp = await api.experiments.create({
        project_id: id,
        name: expName,
        dataset_name: expDatasetName.trim() || undefined,
        dataset_version: expDatasetVersion.trim() || undefined,
      })
      setExperiments((prev) => [exp, ...prev])
      setExpName('')
      setExpDatasetName('')
      setExpDatasetVersion('')
      setShowExpForm(false)
    } catch (err) {
      alert((err as Error).message)
    }
  }

  const resetTodoForm = () => {
    setTodoTitle('')
    setTodoDesc('')
    setTodoDeadline('')
    setEditingTodo(null)
    setShowTodoForm(false)
  }

  const openEditTodo = (t: Todo) => {
    setEditingTodo(t)
    setTodoTitle(t.title)
    setTodoDesc(t.description || '')
    setTodoDeadline(isoToDatetimeLocalValue(t.deadline))
    setShowTodoForm(true)
  }

  const handleSubmitTodo = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!id) return
    const deadlineIso =
      todoDeadline.trim() === '' ? null : new Date(todoDeadline).toISOString()
    try {
      if (editingTodo) {
        const updated = await api.todos.update(editingTodo.id, {
          title: todoTitle.trim(),
          description: todoDesc.trim() || null,
          deadline: deadlineIso,
        })
        setTodos((prev) => prev.map((x) => (x.id === updated.id ? updated : x)))
      } else {
        const created = await api.todos.create({
          project_id: id,
          title: todoTitle.trim(),
          description: todoDesc.trim() || undefined,
          deadline: deadlineIso || undefined,
        })
        setTodos((prev) => [created, ...prev])
      }
      resetTodoForm()
    } catch (err) {
      alert((err as Error).message)
    }
  }

  const handleDeleteTodo = async (t: Todo) => {
    if (!confirm(`Удалить задачу «${t.title}»?`)) return
    try {
      await api.todos.delete(t.id)
      setTodos((prev) => prev.filter((x) => x.id !== t.id))
      if (editingTodo?.id === t.id) resetTodoForm()
    } catch (err) {
      alert((err as Error).message)
    }
  }

  const handleToggleTodoDone = async (t: Todo) => {
    try {
      const updated = await api.todos.update(t.id, { completed: !t.completed })
      setTodos((prev) => prev.map((x) => (x.id === updated.id ? updated : x)))
      if (editingTodo?.id === t.id) setEditingTodo(updated)
    } catch (err) {
      alert((err as Error).message)
    }
  }

  const handleSyncFromVault = async () => {
    if (!id) return
    setSyncingVault(true)
    try {
      const r = await api.todos.syncFromVault(id)
      const list = await api.todos.list({ project_id: id })
      setTodos(list)
      alert(
        `Синхронизация: обновлено ${r.updated}, создано ${r.created}, пропущено ${r.skipped}` +
          (r.errors.length ? `\nОшибки: ${r.errors.join('; ')}` : '')
      )
    } catch (err) {
      alert((err as Error).message)
    } finally {
      setSyncingVault(false)
    }
  }

  const toggleCompare = useCallback((expId: number) => {
    setCompareIds((prev) =>
      prev.includes(expId) ? prev.filter((x) => x !== expId) : [...prev, expId]
    )
  }, [])

  if (loading) {
    const doneCount = loadingLogs.filter((l) => l.done).length
    const totalSteps = loadingLogs.length || 4
    return (
      <div style={styles.loadingBox}>
        <div style={styles.progressBar}>
          <div
            style={{
              ...styles.progressFill,
              width: `${(doneCount / totalSteps) * 100}%`,
            }}
          />
        </div>
        <div style={styles.loadingLog}>
          {loadingLogs.map((log, i) => (
            <div key={i} style={styles.loadingLogLine}>
              <span style={styles.loadingLogIcon}>{log.done ? '✓' : '○'}</span>
              <span style={log.done ? styles.loadingLogDone : styles.loadingLogPending}>
                {log.step}
              </span>
              {log.done && log.ts && (
                <span style={styles.loadingLogTs}>
                  {new Date(log.ts).toLocaleTimeString('ru', { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                </span>
              )}
            </div>
          ))}
        </div>
      </div>
    )
  }

  if (loadError || !project) {
    return (
      <div style={styles.errorBox}>
        <p style={styles.errorText}>{loadError ?? 'Проект не найден'}</p>
        <Link to="/projects" style={styles.backLink}>
          ← К списку проектов
        </Link>
      </div>
    )
  }

  const chartData = compareExpsWithMetrics.flatMap((exp) =>
    (exp.metrics || [])
      .filter((m) => ['loss', 'accuracy', 'val_loss', 'val_f1'].includes(m.name))
      .map((m) => ({
        step: m.step ?? 0,
        [`${exp.name}_${m.name}`]: m.value,
      }))
  )
  const merged = chartData.reduce((acc: Record<number, Record<string, number>>, d) => {
    const s = d.step
    if (!acc[s]) acc[s] = { step: s }
    Object.entries(d).forEach(([k, v]) => {
      if (k !== 'step') acc[s][k] = v
    })
    return acc
  }, {})
  const chartSeries = Object.values(merged).sort((a, b) => a.step - b.step)

  return (
    <div>
      <div style={styles.breadcrumb}>
        <Link to="/projects">Проекты</Link>
        <span style={styles.breadcrumbSep}>/</span>
        <span>{project.name}</span>
      </div>

      <div style={styles.projectHead}>
        <div>
          <h1 style={styles.title}>{project.name}</h1>
          {project.description && !showEditProject && (
            <p style={styles.desc}>{project.description}</p>
          )}
        </div>
        <button
          type="button"
          style={styles.btn}
          onClick={() => {
            setShowEditProject((v) => !v)
            setEdProjectName(project.name)
            setEdProjectDesc(project.description || '')
          }}
        >
          {showEditProject ? 'Отмена' : 'Изменить проект'}
        </button>
      </div>

      {showEditProject && (
        <form style={styles.formCol} onSubmit={handleUpdateProject}>
          <input
            placeholder="Название"
            value={edProjectName}
            onChange={(e) => setEdProjectName(e.target.value)}
            required
            style={styles.input}
          />
          <textarea
            placeholder="Описание"
            value={edProjectDesc}
            onChange={(e) => setEdProjectDesc(e.target.value)}
            style={{ ...styles.input, minHeight: 60 }}
          />
          <button type="submit" style={styles.btnPrimary} disabled={savingProject}>
            {savingProject ? '…' : 'Сохранить'}
          </button>
        </form>
      )}

      <div style={styles.tabs}>
        <button
          style={{
            ...styles.tab,
            ...(tab === 'experiments' ? styles.tabActive : {}),
          }}
          onClick={() => setTab('experiments')}
        >
          Эксперименты ({experiments.length})
        </button>
        <button
          style={{
            ...styles.tab,
            ...(tab === 'models' ? styles.tabActive : {}),
          }}
          onClick={() => setTab('models')}
        >
          Модели ({models.length})
        </button>
        <button
          style={{
            ...styles.tab,
            ...(tab === 'todos' ? styles.tabActive : {}),
          }}
          onClick={() => setTab('todos')}
        >
          Задачи ({todos.length})
        </button>
      </div>

      {tab === 'experiments' && (
        <>
          <div style={styles.header}>
            <button
              style={styles.btn}
              onClick={() => setShowExpForm(!showExpForm)}
            >
              {showExpForm ? 'Отмена' : '+ Новый эксперимент'}
            </button>
          </div>

          {showExpForm && (
            <form style={styles.formCol} onSubmit={handleCreateExperiment}>
              <input
                placeholder="Название эксперимента"
                value={expName}
                onChange={(e) => setExpName(e.target.value)}
                required
                style={styles.input}
              />
              <div style={styles.row}>
                <input
                  placeholder="Датасет (lineage), опционально"
                  value={expDatasetName}
                  onChange={(e) => setExpDatasetName(e.target.value)}
                  style={styles.input}
                />
                <input
                  placeholder="Версия датасета"
                  value={expDatasetVersion}
                  onChange={(e) => setExpDatasetVersion(e.target.value)}
                  style={styles.input}
                />
              </div>
              <button type="submit" style={styles.btnPrimary}>
                Создать
              </button>
            </form>
          )}

          {compareApiResult && compareApiResult.experiments.length >= 2 && (
            <div style={styles.chartBox}>
              <h3>Сводная таблица (API compare)</h3>
              <p style={styles.hint}>
                Последние значения метрик по каждому имени (по максимальному step). Удобно для отчёта и диплома.
              </p>
              <div style={styles.tableWrap}>
                <table style={styles.table}>
                  <thead>
                    <tr>
                      <th style={styles.th}>Эксперимент</th>
                      <th style={styles.th}>Датасет</th>
                      {compareApiResult.metric_names.map((mn) => (
                        <th key={mn} style={styles.th}>
                          {mn}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {compareApiResult.experiments.map((row) => (
                      <tr key={row.experiment_id}>
                        <td style={styles.mono}>{row.name}</td>
                        <td style={styles.mono}>
                          {row.dataset_name || '—'}
                          {row.dataset_version ? ` @ ${row.dataset_version}` : ''}
                        </td>
                        {compareApiResult.metric_names.map((mn) => (
                          <td key={mn} style={styles.mono}>
                            {row.last_metrics[mn] != null
                              ? row.last_metrics[mn].toFixed(6)
                              : '—'}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {compareIds.length > 0 && chartSeries.length > 0 && (
            <div style={styles.chartBox}>
              <h3>Сравнение метрик (график)</h3>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={chartSeries}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                  <XAxis dataKey="step" stroke="var(--text-secondary)" />
                  <YAxis stroke="var(--text-secondary)" />
                  <Tooltip
                    contentStyle={{
                      background: 'var(--bg-secondary)',
                      border: '1px solid var(--border)',
                    }}
                  />
                  <Legend />
                  {Object.keys(chartSeries[0] || {}).filter((k) => k !== 'step').map((k, i) => (
                    <Line
                      key={k}
                      type="monotone"
                      dataKey={k}
                      stroke={['#58a6ff', '#3fb950', '#d29922', '#f85149'][i % 4]}
                      dot={false}
                    />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}

          <div style={styles.tableWrap}>
            <table style={styles.table}>
              <thead>
                <tr>
                  <th style={styles.th}>Сравнить</th>
                  <th style={styles.th}>Название</th>
                  <th style={styles.th}>Статус</th>
                  <th style={styles.th}>Метрики</th>
                  <th style={styles.th}>Дата</th>
                  <th style={styles.th} />
                </tr>
              </thead>
              <tbody>
                {experiments
                  .slice(expPage * PAGE_SIZE, expPage * PAGE_SIZE + PAGE_SIZE)
                  .map((exp) => (
                  <tr key={exp.id}>
                    <td>
                      <input
                        type="checkbox"
                        checked={compareIds.includes(exp.id)}
                        onChange={() => toggleCompare(exp.id)}
                      />
                    </td>
                    <td>
                      <Link to={`/projects/${id}/experiments/${exp.id}`}>
                        {exp.name}
                      </Link>
                    </td>
                    <td>
                      <span
                        style={{
                          ...styles.badge,
                          background:
                            exp.status === 'completed'
                              ? 'var(--success)'
                              : exp.status === 'failed'
                              ? 'var(--error)'
                              : 'var(--warning)',
                        }}
                      >
                        {exp.status}
                      </span>
                    </td>
                    <td style={styles.mono}>
                      {exp.metrics?.length
                        ? exp.metrics.slice(-3).map((m) => `${m.name}=${m.value.toFixed(4)}`).join(', ')
                        : '—'}
                    </td>
                    <td style={styles.date}>
                      {exp.created_at
                        ? new Date(exp.created_at).toLocaleString('ru')
                        : '-'}
                    </td>
                    <td>
                      <button
                        type="button"
                        style={styles.btnDangerSmall}
                        title="Удалить эксперимент"
                        onClick={() => handleDeleteExperiment(exp)}
                      >
                        Удалить
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {experiments.length > PAGE_SIZE && (
              <div style={styles.pagination}>
                <button
                  style={{ ...styles.pageBtn, ...(expPage === 0 ? styles.pageBtnDisabled : {}) }}
                  disabled={expPage === 0}
                  onClick={() => setExpPage((p) => p - 1)}
                >
                  ← Назад
                </button>
                <span style={styles.pageInfo}>
                  {expPage * PAGE_SIZE + 1}–{Math.min(expPage * PAGE_SIZE + PAGE_SIZE, experiments.length)} из {experiments.length}
                </span>
                <button
                  style={{ ...styles.pageBtn, ...(expPage >= Math.ceil(experiments.length / PAGE_SIZE) - 1 ? styles.pageBtnDisabled : {}) }}
                  disabled={expPage >= Math.ceil(experiments.length / PAGE_SIZE) - 1}
                  onClick={() => setExpPage((p) => p + 1)}
                >
                  Вперёд →
                </button>
              </div>
            )}
          </div>
        </>
      )}

      {tab === 'models' && (
        <>
          <div style={styles.header}>
            <button
              style={styles.btn}
              onClick={() => setShowModelForm(!showModelForm)}
            >
              {showModelForm ? 'Отмена' : '+ Зарегистрировать модель'}
            </button>
          </div>
          {showModelForm && (
            <form style={styles.form} onSubmit={handleCreateModel}>
              <input
                placeholder="Название модели"
                value={modelName}
                onChange={(e) => setModelName(e.target.value)}
                required
                style={styles.input}
              />
              <textarea
                placeholder="Описание"
                value={modelDesc}
                onChange={(e) => setModelDesc(e.target.value)}
                style={{ ...styles.input, minHeight: 60 }}
              />
              <button type="submit" style={styles.btnPrimary}>
                Создать
              </button>
            </form>
          )}
          <div style={styles.grid}>
          {models
            .slice(modelPage * PAGE_SIZE, modelPage * PAGE_SIZE + PAGE_SIZE)
            .map((m) => (
            <Link key={m.id} to={`/projects/${id}/models/${m.id}`} style={styles.card}>
              <h3>{m.name}</h3>
              {m.description && <p style={styles.cardDesc}>{m.description}</p>}
              <p style={styles.muted}>
                Версий: {m.versions_count ?? m.versions?.length ?? 0}
              </p>
            </Link>
          ))}
          {models.length > PAGE_SIZE && (
            <div style={{ ...styles.pagination, gridColumn: '1 / -1' }}>
              <button
                style={{ ...styles.pageBtn, ...(modelPage === 0 ? styles.pageBtnDisabled : {}) }}
                disabled={modelPage === 0}
                onClick={() => setModelPage((p) => p - 1)}
              >
                ← Назад
              </button>
              <span style={styles.pageInfo}>
                {modelPage * PAGE_SIZE + 1}–{Math.min(modelPage * PAGE_SIZE + PAGE_SIZE, models.length)} из {models.length}
              </span>
              <button
                style={{ ...styles.pageBtn, ...(modelPage >= Math.ceil(models.length / PAGE_SIZE) - 1 ? styles.pageBtnDisabled : {}) }}
                disabled={modelPage >= Math.ceil(models.length / PAGE_SIZE) - 1}
                onClick={() => setModelPage((p) => p + 1)}
              >
                Вперёд →
              </button>
            </div>
          )}
          {models.length === 0 && !showModelForm && (
            <p style={{ ...styles.empty, gridColumn: '1 / -1' }}>Нет зарегистрированных моделей.</p>
          )}
          </div>
        </>
      )}

      {tab === 'todos' && (
        <>
          <div style={{ ...styles.header, display: 'flex', flexWrap: 'wrap', gap: '0.75rem', alignItems: 'center' }}>
            <button
              type="button"
              style={styles.btn}
              onClick={() => {
                if (showTodoForm || editingTodo) resetTodoForm()
                else {
                  setEditingTodo(null)
                  setTodoTitle('')
                  setTodoDesc('')
                  setTodoDeadline('')
                  setShowTodoForm(true)
                }
              }}
            >
              {showTodoForm || editingTodo ? 'Отмена' : '+ Новая задача'}
            </button>
            {vaultEnabled && (
              <button
                type="button"
                style={styles.btn}
                disabled={syncingVault}
                onClick={() => void handleSyncFromVault()}
              >
                {syncingVault ? 'Синхронизация…' : 'Синхронизировать из Obsidian'}
              </button>
            )}
            {!vaultEnabled && (
              <span style={styles.hint}>Vault не настроен на сервере — задачи только в приложении.</span>
            )}
          </div>

          {(showTodoForm || editingTodo !== null) && (
            <form style={styles.formCol} onSubmit={handleSubmitTodo}>
              <input
                placeholder="Заголовок"
                value={todoTitle}
                onChange={(e) => setTodoTitle(e.target.value)}
                required
                style={styles.input}
              />
              <textarea
                placeholder="Описание (в vault попадёт в тело заметки)"
                value={todoDesc}
                onChange={(e) => setTodoDesc(e.target.value)}
                style={{ ...styles.input, minHeight: 80 }}
              />
              <label style={styles.hint}>
                Дедлайн (локальное время)
                <input
                  type="datetime-local"
                  value={todoDeadline}
                  onChange={(e) => setTodoDeadline(e.target.value)}
                  style={{ ...styles.input, display: 'block', marginTop: 6, maxWidth: 280 }}
                />
              </label>
              <div style={styles.row}>
                <button type="submit" style={styles.btnPrimary}>
                  {editingTodo ? 'Сохранить' : 'Создать'}
                </button>
                <button type="button" style={styles.btn} onClick={resetTodoForm}>
                  Сброс
                </button>
              </div>
            </form>
          )}

          <div style={styles.tableWrap}>
            <table style={styles.table}>
              <thead>
                <tr>
                  <th style={styles.th}>Готово</th>
                  <th style={styles.th}>Задача</th>
                  <th style={styles.th}>Дедлайн</th>
                  <th style={styles.th}>Obsidian</th>
                  <th style={styles.th} />
                </tr>
              </thead>
              <tbody>
                {todos.map((t) => (
                  <tr key={t.id}>
                    <td>
                      <input
                        type="checkbox"
                        checked={t.completed}
                        onChange={() => void handleToggleTodoDone(t)}
                        title="Отметить выполненной"
                      />
                    </td>
                    <td>
                      <span style={t.completed ? styles.todoTitleDone : undefined}>{t.title}</span>
                      {t.description && (
                        <p style={styles.todoDescPreview}>{t.description.slice(0, 120)}{t.description.length > 120 ? '…' : ''}</p>
                      )}
                    </td>
                    <td
                      style={{
                        ...styles.date,
                        ...(todoIsOverdue(t) ? styles.todoOverdue : {}),
                      }}
                    >
                      {t.deadline
                        ? new Date(t.deadline).toLocaleString('ru')
                        : '—'}
                      {todoIsOverdue(t) && ' (просрочено)'}
                    </td>
                    <td>
                      {t.obsidian_open_url ? (
                        <a href={t.obsidian_open_url} style={styles.obsidianLink}>
                          Открыть
                        </a>
                      ) : (
                        '—'
                      )}
                    </td>
                    <td>
                      <button type="button" style={styles.btn} onClick={() => openEditTodo(t)}>
                        Изменить
                      </button>{' '}
                      <button
                        type="button"
                        style={styles.btnDangerSmall}
                        onClick={() => void handleDeleteTodo(t)}
                      >
                        Удалить
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {todos.length === 0 && !showTodoForm && (
              <p style={styles.empty}>Нет задач. Создайте или импортируйте из Obsidian.</p>
            )}
          </div>
        </>
      )}
    </div>
  )
}

const styles: Record<string, React.CSSProperties> = {
  loadingBox: {
    padding: '2rem',
    maxWidth: 420,
  },
  progressBar: {
    height: 6,
    background: 'var(--bg-tertiary)',
    borderRadius: 3,
    overflow: 'hidden',
    marginBottom: '1rem',
  },
  progressFill: {
    height: '100%',
    background: 'var(--accent)',
    borderRadius: 3,
    transition: 'width 0.3s ease',
  },
  loadingLog: {
    fontFamily: 'var(--font-mono)',
    fontSize: '0.9rem',
  },
  loadingLogLine: {
    display: 'flex',
    alignItems: 'center',
    gap: '0.5rem',
    marginBottom: '0.35rem',
  },
  loadingLogIcon: {
    width: '1.2em',
    color: 'var(--accent)',
  },
  loadingLogPending: {
    color: 'var(--text-secondary)',
  },
  loadingLogDone: {
    color: 'var(--text-primary)',
  },
  loadingLogTs: {
    marginLeft: 'auto',
    color: 'var(--text-secondary)',
    fontSize: '0.8rem',
  },
  breadcrumb: { marginBottom: '0.5rem', color: 'var(--text-secondary)', fontSize: '0.9rem' },
  breadcrumbSep: { margin: '0 0.5rem' },
  projectHead: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    gap: '1rem',
    marginBottom: '0.5rem',
    flexWrap: 'wrap',
  },
  title: { margin: '0 0 0.5rem', fontSize: '1.5rem' },
  desc: { margin: '0 0 1.5rem', color: 'var(--text-secondary)' },
  btnDangerSmall: {
    padding: '0.25rem 0.5rem',
    fontSize: '0.8rem',
    background: 'transparent',
    border: '1px solid var(--error)',
    color: 'var(--error)',
    borderRadius: 4,
    cursor: 'pointer',
  },
  tabs: { display: 'flex', gap: '0.5rem', marginBottom: '1.5rem' },
  tab: {
    padding: '0.5rem 1rem',
    background: 'transparent',
    border: '1px solid var(--border)',
    borderRadius: 6,
    color: 'var(--text-secondary)',
  },
  tabActive: { background: 'var(--bg-tertiary)', color: 'var(--text-primary)' },
  todoTitleDone: { textDecoration: 'line-through', color: 'var(--text-secondary)' },
  todoDescPreview: {
    margin: '0.25rem 0 0',
    fontSize: '0.85rem',
    color: 'var(--text-secondary)',
  },
  todoOverdue: { color: 'var(--error)', fontWeight: 600 },
  obsidianLink: { color: 'var(--accent)' },
  header: { marginBottom: '1rem' },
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
    gap: '0.75rem',
    marginBottom: '1rem',
  },
  formCol: {
    display: 'flex',
    flexDirection: 'column',
    gap: '0.75rem',
    marginBottom: '1rem',
    maxWidth: 560,
  },
  row: {
    display: 'flex',
    gap: '0.5rem',
    flexWrap: 'wrap',
  },
  hint: {
    margin: '0 0 0.75rem',
    fontSize: '0.85rem',
    color: 'var(--text-secondary)',
  },
  input: {
    flex: 1,
    padding: '0.5rem 0.75rem',
    background: 'var(--bg-primary)',
    border: '1px solid var(--border)',
    borderRadius: 6,
    color: 'var(--text-primary)',
  },
  chartBox: {
    marginBottom: '1.5rem',
    padding: '1rem',
    background: 'var(--bg-secondary)',
    borderRadius: 8,
    border: '1px solid var(--border)',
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
  badge: {
    padding: '0.2rem 0.5rem',
    borderRadius: 4,
    fontSize: '0.8rem',
    color: 'var(--bg-primary)',
  },
  grid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))',
    gap: '1rem',
  },
  card: {
    display: 'block',
    padding: '1.25rem',
    background: 'var(--bg-secondary)',
    border: '1px solid var(--border)',
    borderRadius: 8,
    textDecoration: 'none',
    color: 'inherit',
    transition: 'border-color 0.2s',
  },
  cardDesc: { margin: '0.5rem 0', color: 'var(--text-secondary)', fontSize: '0.9rem' },
  muted: { margin: 0, color: 'var(--text-secondary)', fontSize: '0.85rem' },
  empty: { color: 'var(--text-secondary)' },
  pagination: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '1rem',
    marginTop: '1rem',
    padding: '0.5rem',
  },
  pageBtn: {
    padding: '0.35rem 0.75rem',
    background: 'var(--bg-tertiary)',
    border: '1px solid var(--border)',
    borderRadius: 6,
    color: 'var(--text-primary)',
    fontSize: '0.9rem',
    cursor: 'pointer',
  },
  pageBtnDisabled: {
    opacity: 0.5,
    cursor: 'not-allowed',
  },
  pageInfo: { color: 'var(--text-secondary)', fontSize: '0.9rem' },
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
