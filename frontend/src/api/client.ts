const API_BASE = '/api';
const TOKEN_KEY = 'mlops_token';

function formatApiError(payload: unknown, fallback: string): string {
  if (payload && typeof payload === 'object' && 'detail' in payload) {
    const d = (payload as { detail: unknown }).detail;
    if (typeof d === 'string') return d;
    if (Array.isArray(d)) {
      return d
        .map((item) =>
          typeof item === 'object' && item && 'msg' in item
            ? String((item as { msg: unknown }).msg)
            : JSON.stringify(item)
        )
        .join(' ');
    }
  }
  return fallback;
}

function getAuthHeaders(): Record<string, string> {
  const token = localStorage.getItem(TOKEN_KEY);
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...getAuthHeaders(),
      ...options.headers,
    },
  });
  if (res.status === 401 && !path.startsWith('/auth/')) {
    localStorage.removeItem(TOKEN_KEY);
    window.location.href = '/login';
    throw new Error('Требуется авторизация');
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(formatApiError(err, res.statusText));
  }
  if (res.status === 204) return {} as T;
  return res.json();
}

export const api = {
  projects: {
    list: () => request<Project[]>('/projects'),
    get: (id: number) => request<Project>(`/projects/${id}`),
    create: (data: { name: string; description?: string; tags?: string }) =>
      request<Project>('/projects', { method: 'POST', body: JSON.stringify(data) }),
    update: (id: number, data: Partial<Project>) =>
      request<Project>(`/projects/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
    delete: (id: number) =>
      request<{ ok: boolean }>(`/projects/${id}`, { method: 'DELETE' }),
  },
  experiments: {
    list: (projectId: number, includeMetrics = false) =>
      request<Experiment[]>(`/experiments?project_id=${projectId}&include_metrics=${includeMetrics}`),
    get: (id: number) => request<Experiment>(`/experiments/${id}`),
    create: (data: {
      project_id: number;
      name: string;
      parameters?: Record<string, unknown>;
      dataset_name?: string;
      dataset_version?: string;
    }) => request<Experiment>('/experiments', { method: 'POST', body: JSON.stringify(data) }),
    update: (
      id: number,
      data: {
        name?: string;
        status?: string;
        parameters?: Record<string, unknown>;
        dataset_name?: string | null;
        dataset_version?: string | null;
      }
    ) => request<Experiment>(`/experiments/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
    logMetrics: (id: number, metrics: { name: string; value: number; step?: number }[]) =>
      request<{ logged: number }>(`/experiments/${id}/metrics`, {
        method: 'POST',
        body: JSON.stringify(metrics),
      }),
    getMetrics: (id: number) => request<Metric[]>(`/experiments/${id}/metrics`),
    delete: (id: number) =>
      request<{ ok: boolean }>(`/experiments/${id}`, { method: 'DELETE' }),
    compare: (experimentIds: number[]) =>
      request<ExperimentCompareResult>('/experiments/compare', {
        method: 'POST',
        body: JSON.stringify({ experiment_ids: experimentIds }),
      }),
  },
  models: {
    list: (projectId: number) =>
      request<Model[]>(`/models?project_id=${projectId}`),
    get: (id: number) => request<Model>(`/models/${id}`),
    create: (data: { project_id: number; name: string; description?: string }) =>
      request<Model>('/models', { method: 'POST', body: JSON.stringify(data) }),
    createVersion: (
      modelId: number,
      data: {
        experiment_id?: number;
        metrics?: Record<string, number>;
        parameters?: Record<string, unknown>;
        stage?: ModelStage;
      }
    ) =>
      request<ModelVersion>(`/models/${modelId}/versions`, {
        method: 'POST',
        body: JSON.stringify(data),
      }),
    listVersions: (modelId: number) =>
      request<ModelVersion[]>(`/models/${modelId}/versions`),
    updateVersionStage: (modelId: number, versionId: number, stage: ModelStage) =>
      request<ModelVersion>(`/models/${modelId}/versions/${versionId}`, {
        method: 'PATCH',
        body: JSON.stringify({ stage }),
      }),
    delete: (id: number) =>
      request<{ ok: boolean }>(`/models/${id}`, { method: 'DELETE' }),
  },
  artifacts: {
    listByExperiment: (experimentId: number) =>
      request<Artifact[]>(`/artifacts?experiment_id=${experimentId}`),
    upload: async (experimentId: number, file: File): Promise<ArtifactUploadResponse> => {
      const form = new FormData();
      form.append('experiment_id', String(experimentId));
      form.append('artifact_type', 'file');
      form.append('file', file);
      const res = await fetch(`${API_BASE}/artifacts`, {
        method: 'POST',
        headers: getAuthHeaders(),
        body: form,
      });
      if (res.status === 401 && !window.location.pathname.includes('/login')) {
        localStorage.removeItem(TOKEN_KEY);
        window.location.href = '/login';
        throw new Error('Требуется авторизация');
      }
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(
          typeof err.detail === 'string' ? err.detail : JSON.stringify(err.detail) || res.statusText
        );
      }
      return res.json();
    },
    download: async (artifactId: number, filename: string) => {
      const res = await fetch(`${API_BASE}/artifacts/${artifactId}/download`, {
        headers: getAuthHeaders(),
      });
      if (res.status === 401) {
        localStorage.removeItem(TOKEN_KEY);
        window.location.href = '/login';
        throw new Error('Требуется авторизация');
      }
      if (!res.ok) {
        throw new Error((await res.text()) || res.statusText);
      }
      const blob = await res.blob();
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = filename;
      a.click();
      URL.revokeObjectURL(a.href);
    },
  },
  audit: {
    list: (limit = 100) =>
      request<AuditEvent[]>(`/audit/events?limit=${limit}`),
  },
  todos: {
    list: (params?: {
      project_id?: number;
      completed?: boolean;
      due_before?: string;
      due_after?: string;
    }) => {
      const q = new URLSearchParams();
      if (params?.project_id != null) q.set('project_id', String(params.project_id));
      if (params?.completed != null) q.set('completed', String(params.completed));
      if (params?.due_before) q.set('due_before', params.due_before);
      if (params?.due_after) q.set('due_after', params.due_after);
      const s = q.toString();
      return request<Todo[]>(`/todos${s ? `?${s}` : ''}`);
    },
    get: (id: number) => request<Todo>(`/todos/${id}`),
    create: (data: {
      project_id: number;
      title: string;
      description?: string;
      deadline?: string | null;
      completed?: boolean;
    }) => request<Todo>('/todos', { method: 'POST', body: JSON.stringify(data) }),
    update: (
      id: number,
      data: {
        title?: string;
        description?: string | null;
        deadline?: string | null;
        completed?: boolean;
      }
    ) => request<Todo>(`/todos/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
    delete: (id: number) =>
      request<{ ok: boolean }>(`/todos/${id}`, { method: 'DELETE' }),
    syncFromVault: (projectId: number) =>
      request<TodoSyncResult>(`/todos/sync-from-vault?project_id=${projectId}`, {
        method: 'POST',
      }),
  },
  system: {
    stats: () => request<{ cpu_percent: number; memory_percent: number; memory_used_gb: number; memory_total_gb: number; disk_percent?: number; disk_used_gb?: number; disk_total_gb?: number }>('/system/stats'),
    dashboard: () =>
      request<{
        projects: number;
        experiments: number;
        models: number;
        audit_events: number;
        obsidian_vault_enabled?: boolean;
      }>('/system/dashboard'),
    shutdownInfo: () =>
      request<{
        server_shutdown_enabled: boolean;
        cli_docker_compose: string;
        cli_make: string;
      }>('/system/shutdown-info'),
    shutdown: () =>
      request<{ status: string; message: string }>('/system/shutdown', {
        method: 'POST',
        body: JSON.stringify({ confirm: true }),
      }),
  },
  auth: {
    login: (username: string, password: string) =>
      request<{ access_token: string }>('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ username, password }),
      }),
    register: (username: string, password: string) =>
      request<{ access_token: string }>('/auth/register', {
        method: 'POST',
        body: JSON.stringify({ username, password }),
      }),
    logout: () => localStorage.removeItem(TOKEN_KEY),
    setToken: (token: string) => localStorage.setItem(TOKEN_KEY, token),
    getToken: () => localStorage.getItem(TOKEN_KEY),
  },
};

export interface Project {
  id: number;
  name: string;
  description?: string;
  tags?: string;
  created_at?: string;
}

export interface Todo {
  id: number;
  project_id: number;
  user_id?: number | null;
  title: string;
  description?: string | null;
  deadline?: string | null;
  completed: boolean;
  vault_relpath?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
  obsidian_open_url?: string | null;
}

export interface TodoSyncResult {
  updated: number;
  created: number;
  skipped: number;
  errors: string[];
}

export type ModelStage = 'development' | 'staging' | 'production' | 'archived';

export interface Experiment {
  id: number;
  name: string;
  project_id: number;
  parameters?: Record<string, unknown>;
  dataset_name?: string | null;
  dataset_version?: string | null;
  status: string;
  metrics?: Metric[];
  created_at?: string;
}

export interface ExperimentCompareRow {
  experiment_id: number;
  name: string;
  project_id: number;
  status: string;
  dataset_name?: string | null;
  dataset_version?: string | null;
  parameters?: Record<string, unknown>;
  last_metrics: Record<string, number>;
}

export interface ExperimentCompareResult {
  experiments: ExperimentCompareRow[];
  metric_names: string[];
}

export interface AuditEvent {
  id: number;
  user_id?: number | null;
  action: string;
  entity_type: string;
  entity_id?: number | null;
  details?: Record<string, unknown> | null;
  created_at?: string;
}

export interface Metric {
  id?: number;
  name: string;
  value: number;
  step?: number;
}

export interface Artifact {
  id: number;
  name: string;
  artifact_type?: string | null;
  file_size?: number | null;
  experiment_id: number;
  created_at?: string | null;
}

export interface ArtifactUploadResponse {
  id: number;
  name: string;
  artifact_type?: string;
  file_size?: number;
}

export interface Model {
  id: number;
  name: string;
  project_id: number;
  description?: string;
  versions?: ModelVersion[];
  versions_count?: number;
  created_at?: string;
}

export interface ModelVersion {
  id: number;
  version: number;
  experiment_id?: number;
  metrics?: Record<string, number>;
  parameters?: Record<string, unknown>;
  stage?: ModelStage | string;
  created_at?: string;
}
