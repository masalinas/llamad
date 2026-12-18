import type {
  CreateDeploymentRequest,
  CreateNodeRequest,
  Deployment,
  ErrorEnvelope,
  Model,
  Node,
  Preset,
  PresetInput,
  PreviewCommandResponse,
  RpcStatus,
} from './types';

export class ApiClientError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: Record<string, unknown>;

  constructor(status: number, code: string, message: string, details: Record<string, unknown> = {}) {
    super(message);
    this.name = 'ApiClientError';
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export function getApiBaseUrl(): string {
  const configured = import.meta.env?.VITE_API_BASE_URL as string | undefined;
  return configured ? configured.replace(/\/$/, '') : '';
}

export function buildApiUrl(path: string): string {
  return `${getApiBaseUrl()}${path}`;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers: Record<string, string> = {
    Accept: 'application/json',
    ...(init?.body ? { 'Content-Type': 'application/json' } : {}),
    ...(init?.headers as Record<string, string> | undefined),
  };

  const response = await fetch(buildApiUrl(path), {
    ...init,
    headers,
  });

  if (response.status === 204) {
    return undefined as T;
  }

  const text = await response.text();
  let parsed: unknown = null;
  if (text) {
    try {
      parsed = JSON.parse(text);
    } catch {
      parsed = null;
    }
  }

  if (!response.ok) {
    const env = parsed as Partial<ErrorEnvelope> | null;
    if (env?.error && typeof env.error.code === 'string' && typeof env.error.message === 'string') {
      throw new ApiClientError(
        response.status,
        env.error.code,
        env.error.message,
        env.error.details ?? {},
      );
    }
    throw new ApiClientError(
      response.status,
      'HTTP_ERROR',
      `Request failed with HTTP ${response.status}`,
      { raw: text },
    );
  }

  return parsed as T;
}

export const apiClient = {
  // Nodes
  listNodes: () => request<Node[]>('/api/v1/nodes'),
  getNode: (id: string) => request<Node>(`/api/v1/nodes/${encodeURIComponent(id)}`),
  createNode: (payload: CreateNodeRequest) =>
    request<Node>('/api/v1/nodes', { method: 'POST', body: JSON.stringify(payload) }),
  deleteNode: (id: string) =>
    request<void>(`/api/v1/nodes/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  startNodeRpc: (id: string) =>
    request<RpcStatus>(`/api/v1/nodes/${encodeURIComponent(id)}/rpc/start`, { method: 'POST' }),
  stopNodeRpc: (id: string) =>
    request<RpcStatus>(`/api/v1/nodes/${encodeURIComponent(id)}/rpc/stop`, { method: 'POST' }),
  restartNodeRpc: (id: string) =>
    request<RpcStatus>(`/api/v1/nodes/${encodeURIComponent(id)}/rpc/restart`, { method: 'POST' }),
  nodeRpcLogsUrl: (id: string, tail = 100) =>
    buildApiUrl(`/api/v1/nodes/${encodeURIComponent(id)}/rpc/logs?tail=${tail}`),

  // Models
  listModels: () => request<Model[]>('/api/v1/models'),
  scanModels: () => request<Model[]>('/api/v1/models/scan', { method: 'POST' }),

  // Deployments
  listDeployments: () => request<Deployment[]>('/api/v1/deployments'),
  getDeployment: (id: string) => request<Deployment>(`/api/v1/deployments/${encodeURIComponent(id)}`),
  previewDeploymentCommand: (payload: CreateDeploymentRequest) =>
    request<PreviewCommandResponse>('/api/v1/deployments/preview-command', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  createDeployment: (payload: CreateDeploymentRequest) =>
    request<Deployment>('/api/v1/deployments', { method: 'POST', body: JSON.stringify(payload) }),
  stopDeployment: (id: string) =>
    request<Deployment>(`/api/v1/deployments/${encodeURIComponent(id)}/stop`, { method: 'POST' }),
  restartDeployment: (id: string) =>
    request<Deployment>(`/api/v1/deployments/${encodeURIComponent(id)}/restart`, { method: 'POST' }),
  deleteDeployment: (id: string) =>
    request<void>(`/api/v1/deployments/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  deploymentLogsUrl: (id: string, tail = 100) =>
    buildApiUrl(`/api/v1/deployments/${encodeURIComponent(id)}/logs?tail=${tail}`),

  // Presets
  listPresets: () => request<Preset[]>('/api/v1/presets'),
  getPreset: (id: string) => request<Preset>(`/api/v1/presets/${encodeURIComponent(id)}`),
  createPreset: (payload: PresetInput) =>
    request<Preset>('/api/v1/presets', { method: 'POST', body: JSON.stringify(payload) }),
  updatePreset: (id: string, payload: PresetInput) =>
    request<Preset>(`/api/v1/presets/${encodeURIComponent(id)}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  deletePreset: (id: string) =>
    request<void>(`/api/v1/presets/${encodeURIComponent(id)}`, { method: 'DELETE' }),

  // Events
  eventsUrl: () => buildApiUrl('/api/v1/events'),
};
