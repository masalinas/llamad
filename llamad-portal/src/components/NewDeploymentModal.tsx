import { useEffect, useMemo, useState, type FormEvent } from 'react';
import { BookmarkPlus, ChevronDown, ChevronRight, Rocket, Terminal, X } from 'lucide-react';
import { apiClient, ApiClientError } from '../api/client';
import type {
  CreateDeploymentRequest,
  DeploymentNodeSplit,
  FlashAttentionMode,
  KvCacheType,
  Model,
  Node,
  Preset,
  PresetInput,
  SplitMode,
} from '../api/types';

interface NewDeploymentModalProps {
  open: boolean;
  nodes: Node[];
  models: Model[];
  presets: Preset[];
  initialModelPath?: string | null;
  initialPreset?: Preset | null;
  onClose: () => void;
  onLaunch: (payload: CreateDeploymentRequest) => Promise<void>;
  onSavePreset: (payload: PresetInput) => Promise<void>;
}

const KV_TYPES: KvCacheType[] = [
  'q8_0',
  'f16',
  'bf16',
  'f32',
  'q4_0',
  'q4_1',
  'iq4_nl',
  'q5_0',
  'q5_1',
];

export function NewDeploymentModal({
  open,
  nodes,
  models,
  presets,
  initialModelPath,
  initialPreset,
  onClose,
  onLaunch,
  onSavePreset,
}: NewDeploymentModalProps) {
  const [name, setName] = useState('llm-cluster-8081');
  const [modelPath, setModelPath] = useState('');
  const [host, setHost] = useState('0.0.0.0');
  const [port, setPort] = useState(8081);
  const [contextSize, setContextSize] = useState(8192);
  const [splitMode, setSplitMode] = useState<SplitMode>('layer');
  const [gpuLayers, setGpuLayers] = useState(99);
  const [flashAttention, setFlashAttention] = useState<FlashAttentionMode>('on');
  const [cacheTypeK, setCacheTypeK] = useState<KvCacheType>('q8_0');
  const [cacheTypeV, setCacheTypeV] = useState<KvCacheType>('q8_0');
  const [extraArgsText, setExtraArgsText] = useState('');
  const [selectedNodes, setSelectedNodes] = useState<Record<string, number>>({});
  const [showAdvanced, setShowAdvanced] = useState(false);

  const [previewCommand, setPreviewCommand] = useState<string>('');
  const [previewError, setPreviewError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [savingPreset, setSavingPreset] = useState(false);

  // Initialize form whenever modal opens
  useEffect(() => {
    if (!open) return;
    setSubmitError(null);
    setPreviewError(null);

    if (initialPreset) {
      applyConfig(initialPreset.config);
      return;
    }

    const defaultModel = initialModelPath || models[0]?.path || '';
    setModelPath(defaultModel);
    setName(`llm-cluster-${port}`);

    if (nodes.length > 0) {
      const equal = Number((1 / nodes.length).toFixed(2));
      const initial: Record<string, number> = {};
      for (const n of nodes) {
        initial[n.id] = equal;
      }
      setSelectedNodes(initial);
    } else {
      setSelectedNodes({});
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, initialModelPath, initialPreset]);

  const applyConfig = (cfg: CreateDeploymentRequest) => {
    setName(cfg.name);
    setModelPath(cfg.modelPath);
    setHost(cfg.host);
    setPort(cfg.port);
    setContextSize(cfg.contextSize);
    setSplitMode(cfg.splitMode);
    setGpuLayers(cfg.gpuLayers);
    setFlashAttention(cfg.flashAttention);
    setCacheTypeK(cfg.cacheTypeK);
    setCacheTypeV(cfg.cacheTypeV);
    setExtraArgsText(cfg.extraArgs.join(' '));
    const nextMap: Record<string, number> = {};
    for (const entry of cfg.nodes) {
      nextMap[entry.nodeId] = entry.tensorSplit;
    }
    setSelectedNodes(nextMap);
  };

  const payload = useMemo<CreateDeploymentRequest | null>(() => {
    const activeNodes: DeploymentNodeSplit[] = Object.entries(selectedNodes)
      .filter(([, weight]) => weight > 0)
      .map(([nodeId, tensorSplit]) => ({ nodeId, tensorSplit }));

    if (!modelPath.trim() || activeNodes.length === 0) {
      return null;
    }

    const extraArgs = extraArgsText
      .trim()
      .split(/\s+/)
      .filter(Boolean);

    return {
      name: name.trim() || `llm-cluster-${port}`,
      modelPath: modelPath.trim(),
      host: host.trim() || '0.0.0.0',
      port: Number(port),
      splitMode,
      gpuLayers: Number(gpuLayers),
      contextSize: Number(contextSize),
      flashAttention,
      cacheTypeK,
      cacheTypeV,
      nodes: activeNodes,
      extraArgs,
    };
  }, [
    name,
    modelPath,
    host,
    port,
    splitMode,
    gpuLayers,
    contextSize,
    flashAttention,
    cacheTypeK,
    cacheTypeV,
    selectedNodes,
    extraArgsText,
  ]);

  // Debounced live command preview via POST /api/v1/deployments/preview-command
  useEffect(() => {
    if (!open || !payload) {
      setPreviewCommand('');
      return;
    }

    let cancelled = false;
    const timer = setTimeout(async () => {
      try {
        const res = await apiClient.previewDeploymentCommand(payload);
        if (!cancelled) {
          setPreviewCommand(res.command);
          setPreviewError(null);
        }
      } catch (err) {
        if (!cancelled) {
          setPreviewCommand('');
          setPreviewError(
            err instanceof ApiClientError ? `${err.code}: ${err.message}` : 'Error en vista previa',
          );
        }
      }
    }, 200);

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [open, payload]);

  if (!open) return null;

  const toggleNode = (nodeId: string) => {
    setSelectedNodes((prev) => {
      const next = { ...prev };
      if (nodeId in next) {
        delete next[nodeId];
      } else {
        next[nodeId] = 0.5;
      }
      return next;
    });
  };

  const updateWeight = (nodeId: string, weight: number) => {
    setSelectedNodes((prev) => ({ ...prev, [nodeId]: Number(weight.toFixed(2)) }));
  };

  const normalizeWeights = () => {
    const entries = Object.entries(selectedNodes);
    const total = entries.reduce((acc, [, v]) => acc + v, 0);
    if (total <= 0) return;
    const next: Record<string, number> = {};
    for (const [id, val] of entries) {
      next[id] = Math.max(0.01, Number((val / total).toFixed(2)));
    }
    setSelectedNodes(next);
  };

  const handleLaunch = async (ev: FormEvent) => {
    ev.preventDefault();
    if (!payload) {
      setSubmitError('Selecciona un modelo y al menos un nodo GPU.');
      return;
    }
    setSubmitError(null);
    setSubmitting(true);
    try {
      await onLaunch(payload);
      onClose();
    } catch (err) {
      if (err instanceof ApiClientError) {
        setSubmitError(`${err.code}: ${err.message}`);
      } else {
        setSubmitError(err instanceof Error ? err.message : 'No se pudo lanzar el despliegue.');
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleSaveAsPreset = async () => {
    if (!payload) return;
    setSavingPreset(true);
    setSubmitError(null);
    try {
      await onSavePreset({
        name: payload.name,
        description: `Split ${payload.splitMode} en ${payload.nodes.length} nodo(s)`,
        config: payload,
      });
    } catch (err) {
      if (err instanceof ApiClientError) {
        setSubmitError(`${err.code}: ${err.message}`);
      } else {
        setSubmitError(err instanceof Error ? err.message : 'Error guardando preset.');
      }
    } finally {
      setSavingPreset(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-xs"
      role="dialog"
      aria-label="Nuevo despliegue llama-server"
    >
      <div className="flex max-h-[92vh] w-full max-w-3xl flex-col rounded-xl border border-slate-800 bg-slate-900 shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
          <div className="flex items-center gap-2.5">
            <Rocket className="h-5 w-5 text-cyan-400" />
            <h2 className="text-base font-semibold text-slate-100">
              Nuevo Despliegue llama-server
            </h2>
          </div>

          <div className="flex items-center gap-2">
            {presets.length > 0 && (
              <select
                aria-label="Cargar Preset"
                defaultValue=""
                onChange={(e) => {
                  const found = presets.find((p) => p.id === e.target.value);
                  if (found) applyConfig(found.config);
                }}
                className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200 focus:border-cyan-500 focus:outline-none"
              >
                <option value="" disabled>
                  Cargar Preset...
                </option>
                {presets.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
            )}
            <button
              type="button"
              onClick={onClose}
              aria-label="Cerrar"
              className="rounded-md p-1 text-slate-400 hover:bg-slate-800 hover:text-slate-100"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        <form onSubmit={handleLaunch} className="flex-1 space-y-5 overflow-y-auto p-5">
          {submitError && (
            <div
              role="alert"
              className="rounded-lg border border-rose-500/40 bg-rose-500/15 px-3.5 py-2.5 text-xs text-rose-200"
            >
              {submitError}
            </div>
          )}

          {/* 1. MODELO */}
          <div className="space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-cyan-400">
              1. Modelo
            </h3>
            <div className="grid gap-3 sm:grid-cols-3">
              <div className="sm:col-span-2">
                <label htmlFor="dep-model" className="mb-1 block text-xs text-slate-300">
                  Modelo local (Ollama / GGUF)
                </label>
                {models.length > 0 ? (
                  <select
                    id="dep-model"
                    value={modelPath}
                    onChange={(e) => setModelPath(e.target.value)}
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100 focus:border-cyan-500 focus:outline-none"
                  >
                    {models.map((m) => (
                      <option key={m.id} value={m.path}>
                        [{m.source.toUpperCase()}] {m.name} ({(m.sizeBytes / 1024 ** 3).toFixed(1)}{' '}
                        GB)
                      </option>
                    ))}
                  </select>
                ) : (
                  <input
                    id="dep-model"
                    required
                    value={modelPath}
                    onChange={(e) => setModelPath(e.target.value)}
                    placeholder="/usr/share/ollama/.ollama/models/blobs/sha256-..."
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-xs text-slate-100 focus:border-cyan-500 focus:outline-none"
                  />
                )}
              </div>
              <div>
                <label htmlFor="dep-name" className="mb-1 block text-xs text-slate-300">
                  Nombre despliegue
                </label>
                <input
                  id="dep-name"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100 focus:border-cyan-500 focus:outline-none"
                />
              </div>
            </div>
          </div>

          {/* 2. NODOS Y REPARTO */}
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-cyan-400">
                2. Nodos y Reparto (--rpc, -sm, -ts)
              </h3>
              <div className="flex items-center gap-3 text-xs">
                <span className="text-slate-400">Split mode:</span>
                {(['layer', 'row', 'none'] as SplitMode[]).map((mode) => (
                  <label key={mode} className="inline-flex items-center gap-1 text-slate-200">
                    <input
                      type="radio"
                      name="splitMode"
                      value={mode}
                      checked={splitMode === mode}
                      onChange={() => setSplitMode(mode)}
                      className="accent-cyan-500"
                    />
                    {mode}
                  </label>
                ))}
                <button
                  type="button"
                  onClick={normalizeWeights}
                  className="rounded border border-slate-700 bg-slate-800 px-2 py-0.5 text-[11px] text-slate-200 hover:bg-slate-700"
                >
                  Normalizar
                </button>
              </div>
            </div>

            <div className="space-y-2 rounded-lg border border-slate-800 bg-slate-950/60 p-3">
              {nodes.length === 0 ? (
                <p className="text-xs text-slate-500">
                  Registra al menos un nodo GPU en la vista "Nodos GPU".
                </p>
              ) : (
                nodes.map((node) => {
                  const checked = node.id in selectedNodes;
                  const weight = selectedNodes[node.id] ?? 0.5;
                  return (
                    <div key={node.id} className="flex flex-wrap items-center gap-3 text-xs">
                      <label className="flex w-52 items-center gap-2 text-slate-200">
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => toggleNode(node.id)}
                          className="h-4 w-4 accent-cyan-500"
                        />
                        <span className="truncate font-medium">{node.name}</span>
                      </label>

                      <input
                        type="range"
                        aria-label={`Peso tensorSplit para ${node.name}`}
                        min={0.05}
                        max={1}
                        step={0.01}
                        disabled={!checked}
                        value={weight}
                        onChange={(e) => updateWeight(node.id, Number(e.target.value))}
                        className="flex-1 accent-cyan-400 disabled:opacity-30"
                      />

                      <span className="w-12 text-right font-mono text-cyan-300">
                        {checked ? weight.toFixed(2) : '—'}
                      </span>
                    </div>
                  );
                })
              )}
            </div>
          </div>

          {/* 3. RED Y CONTEXTO */}
          <div className="space-y-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-cyan-400">
              3. Red y Contexto
            </h3>
            <div className="grid grid-cols-3 gap-3">
              <div>
                <label htmlFor="dep-host" className="mb-1 block text-xs text-slate-300">
                  Host (--host)
                </label>
                <input
                  id="dep-host"
                  value={host}
                  onChange={(e) => setHost(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-xs text-slate-100 focus:border-cyan-500 focus:outline-none"
                />
              </div>
              <div>
                <label htmlFor="dep-port" className="mb-1 block text-xs text-slate-300">
                  Puerto (--port)
                </label>
                <input
                  id="dep-port"
                  type="number"
                  min={1}
                  max={65535}
                  value={port}
                  onChange={(e) => setPort(Number(e.target.value))}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-xs text-slate-100 focus:border-cyan-500 focus:outline-none"
                />
              </div>
              <div>
                <label htmlFor="dep-ctx" className="mb-1 block text-xs text-slate-300">
                  Contexto (-c)
                </label>
                <input
                  id="dep-ctx"
                  type="number"
                  min={128}
                  value={contextSize}
                  onChange={(e) => setContextSize(Number(e.target.value))}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-xs text-slate-100 focus:border-cyan-500 focus:outline-none"
                />
              </div>
            </div>
          </div>

          {/* 4. OPTIMIZACION Y MEMORIA (desplegable) */}
          <div className="rounded-lg border border-slate-800 bg-slate-950/40">
            <button
              type="button"
              onClick={() => setShowAdvanced((v) => !v)}
              className="flex w-full items-center justify-between px-3.5 py-2.5 text-xs font-semibold uppercase tracking-wider text-slate-300 hover:text-cyan-300"
            >
              <span>4. Optimización y Memoria (-ngl, -fa, -ctk, -ctv, flags extra)</span>
              {showAdvanced ? (
                <ChevronDown className="h-4 w-4" />
              ) : (
                <ChevronRight className="h-4 w-4" />
              )}
            </button>

            {showAdvanced && (
              <div className="grid gap-3 border-t border-slate-800 p-3.5 sm:grid-cols-4">
                <div>
                  <label htmlFor="dep-ngl" className="mb-1 block text-xs text-slate-300">
                    GPU Layers (-ngl)
                  </label>
                  <input
                    id="dep-ngl"
                    type="number"
                    min={0}
                    value={gpuLayers}
                    onChange={(e) => setGpuLayers(Number(e.target.value))}
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono text-xs text-slate-100"
                  />
                </div>
                <div>
                  <label htmlFor="dep-fa" className="mb-1 block text-xs text-slate-300">
                    Flash Attention (-fa)
                  </label>
                  <select
                    id="dep-fa"
                    value={flashAttention}
                    onChange={(e) => setFlashAttention(e.target.value as FlashAttentionMode)}
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono text-xs text-slate-100"
                  >
                    <option value="on">on</option>
                    <option value="off">off</option>
                    <option value="auto">auto</option>
                  </select>
                </div>
                <div>
                  <label htmlFor="dep-ctk" className="mb-1 block text-xs text-slate-300">
                    KV Cache K (-ctk)
                  </label>
                  <select
                    id="dep-ctk"
                    value={cacheTypeK}
                    onChange={(e) => setCacheTypeK(e.target.value as KvCacheType)}
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono text-xs text-slate-100"
                  >
                    {KV_TYPES.map((t) => (
                      <option key={t} value={t}>
                        {t}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label htmlFor="dep-ctv" className="mb-1 block text-xs text-slate-300">
                    KV Cache V (-ctv)
                  </label>
                  <select
                    id="dep-ctv"
                    value={cacheTypeV}
                    onChange={(e) => setCacheTypeV(e.target.value as KvCacheType)}
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono text-xs text-slate-100"
                  >
                    {KV_TYPES.map((t) => (
                      <option key={t} value={t}>
                        {t}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="sm:col-span-4">
                  <label htmlFor="dep-extra" className="mb-1 block text-xs text-slate-300">
                    Flags extra (separados por espacio)
                  </label>
                  <input
                    id="dep-extra"
                    value={extraArgsText}
                    onChange={(e) => setExtraArgsText(e.target.value)}
                    placeholder="--metrics --parallel 2"
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 font-mono text-xs text-slate-100"
                  />
                </div>
              </div>
            )}
          </div>

          {/* 5. VISTA PREVIA DEL COMANDO */}
          <div className="space-y-1.5">
            <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
              <Terminal className="h-3.5 w-3.5 text-cyan-400" />
              Vista previa del comando
            </div>
            <pre className="overflow-x-auto rounded-lg border border-slate-800 bg-slate-950 p-3 font-mono text-xs text-emerald-300 whitespace-pre-wrap break-all">
              {previewError ? (
                <span className="text-amber-300">{previewError}</span>
              ) : (
                previewCommand || 'Selecciona un modelo y nodos para previsualizar el comando...'
              )}
            </pre>
          </div>

          <div className="flex flex-wrap items-center justify-end gap-2 border-t border-slate-800 pt-4">
            <button
              type="button"
              disabled={!payload || savingPreset}
              onClick={handleSaveAsPreset}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3.5 py-2 text-xs font-medium text-slate-200 hover:bg-slate-700 disabled:opacity-50"
            >
              <BookmarkPlus className="h-4 w-4" />
              {savingPreset ? 'Guardando...' : 'Guardar como Preset'}
            </button>
            <button
              type="submit"
              disabled={!payload || submitting}
              className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
            >
              <Rocket className="h-4 w-4" />
              {submitting ? 'Lanzando...' : 'Lanzar llama-server'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
