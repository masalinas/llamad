export interface ErrorDetail {
  code: string;
  message: string;
  details: Record<string, unknown>;
}

export interface ErrorEnvelope {
  error: ErrorDetail;
}

export type RpcProcessState = 'running' | 'stopped' | 'starting' | 'error' | 'unknown';

export interface RpcStatus {
  status: RpcProcessState;
  pid: number | null;
  startedAt: string | null;
  errorMessage?: string | null;
}

export interface GpuTelemetry {
  index: number;
  name: string;
  vramTotalMb: number;
  vramUsedMb: number;
  vramFreeMb: number;
  temperatureC: number;
  utilizationPct: number;
}

export type NodeConnectivityStatus = 'online' | 'offline' | 'degraded' | 'unknown';

export interface Node {
  id: string;
  name: string;
  host: string;
  agentPort: number;
  rpcPort: number;
  isLocal: boolean;
  status: NodeConnectivityStatus;
  rpc: RpcStatus;
  gpus: GpuTelemetry[];
}

export interface CreateNodeRequest {
  name: string;
  host: string;
  agentPort: number;
  rpcPort: number;
  isLocal: boolean;
}

export interface LogLineEvent {
  timestamp: string;
  stream: 'stdout' | 'stderr';
  line: string;
}

export type ModelSource = 'ollama' | 'gguf';
export type ModelVramEstimateMethod = 'gguf' | 'heuristic';

export type SplitMode = 'none' | 'layer' | 'row';
export type FlashAttentionMode = 'on' | 'off' | 'auto';
export type KvCacheType =
  | 'f32'
  | 'f16'
  | 'bf16'
  | 'q8_0'
  | 'q4_0'
  | 'q4_1'
  | 'iq4_nl'
  | 'q5_0'
  | 'q5_1';

export interface ModelVramEstimate {
  weightsBytes: number;
  kvCacheBytes: number;
  overheadBytes: number;
  contextSize: number;
  kvCacheType: KvCacheType;
  method: ModelVramEstimateMethod;
}

export interface Model {
  id: string;
  name: string;
  source: ModelSource;
  path: string;
  sizeBytes: number;
  quantization: string | null;
  estimatedVramBytes: number;
  vramEstimate: ModelVramEstimate;
}

export interface DeploymentNodeSplit {
  nodeId: string;
  tensorSplit: number;
}

export interface CreateDeploymentRequest {
  name: string;
  modelPath: string;
  host: string;
  port: number;
  splitMode: SplitMode;
  gpuLayers: number;
  contextSize: number;
  flashAttention: FlashAttentionMode;
  cacheTypeK: KvCacheType;
  cacheTypeV: KvCacheType;
  nodes: DeploymentNodeSplit[];
  extraArgs: string[];
}

export interface PreviewCommandResponse {
  command: string;
  args: string[];
}

export type DeploymentStatus =
  | 'starting'
  | 'loading_model'
  | 'running'
  | 'stopping'
  | 'stopped'
  | 'error';

export interface Deployment {
  id: string;
  name: string;
  status: DeploymentStatus;
  pid: number | null;
  endpointUrl: string | null;
  command: string;
  args: string[];
  config: CreateDeploymentRequest;
  createdAt: string;
  startedAt: string | null;
  stoppedAt: string | null;
  errorMessage: string | null;
}

export interface PresetInput {
  name: string;
  description?: string | null;
  config: CreateDeploymentRequest;
}

export interface Preset {
  id: string;
  name: string;
  description?: string | null;
  config: CreateDeploymentRequest;
  createdAt: string;
  updatedAt: string;
}

export interface NodeMetricsEvent {
  nodeId: string;
  status: NodeConnectivityStatus;
  timestamp: string;
  gpus: GpuTelemetry[];
}

export interface NodeRpcStatusEvent {
  nodeId: string;
  timestamp: string;
  rpc: RpcStatus;
}

export interface DeploymentStatusEvent {
  deploymentId: string;
  status: DeploymentStatus;
  pid: number | null;
  timestamp: string;
  errorMessage: string | null;
}
