import { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  Bookmark,
  Cpu,
  HardDrive,
  Plus,
  Server,
  X,
} from 'lucide-react';
import { apiClient, ApiClientError } from './api/client';
import type {
  CreateDeploymentRequest,
  CreateNodeRequest,
  Deployment,
  Model,
  Node,
  Preset,
  PresetInput,
} from './api/types';
import { LogDrawer } from './components/LogDrawer';
import { NewDeploymentModal } from './components/NewDeploymentModal';
import { StatusBadge } from './components/StatusBadge';
import { useClusterEvents } from './hooks/useClusterEvents';
import { DeploymentsView } from './views/DeploymentsView';
import { ModelsView } from './views/ModelsView';
import { NodesView } from './views/NodesView';
import { PresetsView } from './views/PresetsView';

type TabId = 'nodes' | 'deployments' | 'models' | 'presets';

interface ToastMessage {
  id: number;
  kind: 'error' | 'info';
  text: string;
}

interface ActiveLogTarget {
  title: string;
  subtitle: string;
  url: string;
}

export function App() {
  const [activeTab, setActiveTab] = useState<TabId>('nodes');
  const [nodes, setNodes] = useState<Node[]>([]);
  const [deployments, setDeployments] = useState<Deployment[]>([]);
  const [models, setModels] = useState<Model[]>([]);
  const [presets, setPresets] = useState<Preset[]>([]);
  const [loading, setLoading] = useState(true);

  const [newDeployOpen, setNewDeployOpen] = useState(false);
  const [deployModelPath, setDeployModelPath] = useState<string | null>(null);
  const [deployPreset, setDeployPreset] = useState<Preset | null>(null);
  const [logTarget, setLogTarget] = useState<ActiveLogTarget | null>(null);
  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  const pushToast = useCallback((kind: ToastMessage['kind'], text: string) => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev.slice(-3), { id, kind, text }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 5000);
  }, []);

  const reportError = useCallback(
    (err: unknown) => {
      if (err instanceof ApiClientError) {
        pushToast('error', `${err.code}: ${err.message}`);
      } else {
        pushToast('error', err instanceof Error ? err.message : 'Error inesperado');
      }
    },
    [pushToast],
  );

  const refreshAll = useCallback(async () => {
    try {
      const [n, d, m, p] = await Promise.all([
        apiClient.listNodes(),
        apiClient.listDeployments(),
        apiClient.listModels(),
        apiClient.listPresets(),
      ]);
      setNodes(n);
      setDeployments(d);
      setModels(m);
      setPresets(p);
    } catch (err) {
      reportError(err);
    } finally {
      setLoading(false);
    }
  }, [reportError]);

  useEffect(() => {
    void refreshAll();
  }, [refreshAll]);

  const sseState = useClusterEvents({
    onNodeMetrics: (ev) => {
      setNodes((prev) =>
        prev.map((n) => (n.id === ev.nodeId ? { ...n, status: ev.status, gpus: ev.gpus } : n)),
      );
    },
    onNodeRpcStatus: (ev) => {
      setNodes((prev) =>
        prev.map((n) => (n.id === ev.nodeId ? { ...n, rpc: ev.rpc } : n)),
      );
    },
    onDeploymentStatus: (ev) => {
      setDeployments((prev) =>
        prev.map((d) =>
          d.id === ev.deploymentId
            ? { ...d, status: ev.status, pid: ev.pid, errorMessage: ev.errorMessage }
            : d,
        ),
      );
    },
    onReconnect: () => {
      void refreshAll();
    },
  });

  // Node handlers
  const handleRegisterNode = async (payload: CreateNodeRequest) => {
    const created = await apiClient.createNode(payload);
    setNodes((prev) => [...prev, created]);
    pushToast('info', `Nodo ${created.name} registrado.`);
  };

  const handleDeleteNode = async (id: string) => {
    try {
      await apiClient.deleteNode(id);
      setNodes((prev) => prev.filter((n) => n.id !== id));
    } catch (err) {
      reportError(err);
    }
  };

  const handleRpcAction = async (id: string, action: 'start' | 'stop' | 'restart') => {
    try {
      const rpc =
        action === 'start'
          ? await apiClient.startNodeRpc(id)
          : action === 'stop'
            ? await apiClient.stopNodeRpc(id)
            : await apiClient.restartNodeRpc(id);
      setNodes((prev) => prev.map((n) => (n.id === id ? { ...n, rpc } : n)));
    } catch (err) {
      reportError(err);
    }
  };

  // Model handlers
  const handleScanModels = async () => {
    try {
      const refreshed = await apiClient.scanModels();
      setModels(refreshed);
      pushToast('info', `${refreshed.length} modelo(s) encontrados.`);
    } catch (err) {
      reportError(err);
    }
  };

  // Deployment handlers
  const handleLaunchDeployment = async (payload: CreateDeploymentRequest) => {
    const created = await apiClient.createDeployment(payload);
    setDeployments((prev) => [...prev, created]);
    setActiveTab('deployments');
    pushToast('info', `Despliegue ${created.name} lanzado en :${created.config.port}.`);
  };

  const handleStopDeployment = async (id: string) => {
    try {
      const updated = await apiClient.stopDeployment(id);
      setDeployments((prev) => prev.map((d) => (d.id === id ? updated : d)));
    } catch (err) {
      reportError(err);
    }
  };

  const handleRestartDeployment = async (id: string) => {
    try {
      const updated = await apiClient.restartDeployment(id);
      setDeployments((prev) => prev.map((d) => (d.id === id ? updated : d)));
    } catch (err) {
      reportError(err);
    }
  };

  const handleDeleteDeployment = async (id: string) => {
    try {
      await apiClient.deleteDeployment(id);
      setDeployments((prev) => prev.filter((d) => d.id !== id));
    } catch (err) {
      reportError(err);
    }
  };

  // Preset handlers
  const handleSavePreset = async (payload: PresetInput) => {
    const created = await apiClient.createPreset(payload);
    setPresets((prev) => [...prev, created]);
    pushToast('info', `Preset "${created.name}" guardado.`);
  };

  const handleUpdatePreset = async (id: string, payload: PresetInput) => {
    const updated = await apiClient.updatePreset(id, payload);
    setPresets((prev) => prev.map((p) => (p.id === id ? updated : p)));
    pushToast('info', `Preset "${updated.name}" actualizado.`);
  };

  const handleDeletePreset = async (id: string) => {
    try {
      await apiClient.deletePreset(id);
      setPresets((prev) => prev.filter((p) => p.id !== id));
    } catch (err) {
      reportError(err);
    }
  };

  const openNewDeployment = (opts?: { modelPath?: string; preset?: Preset }) => {
    setDeployModelPath(opts?.modelPath ?? null);
    setDeployPreset(opts?.preset ?? null);
    setNewDeployOpen(true);
  };

  const navItems: Array<{ id: TabId; label: string; icon: typeof Server; count: number }> = [
    { id: 'nodes', label: 'Nodos GPU', icon: Server, count: nodes.length },
    { id: 'deployments', label: 'Despliegues', icon: Cpu, count: deployments.length },
    { id: 'models', label: 'Modelos', icon: HardDrive, count: models.length },
    { id: 'presets', label: 'Presets', icon: Bookmark, count: presets.length },
  ];

  return (
    <div className="flex min-h-screen flex-col bg-slate-950 text-slate-100">
      {/* Topbar */}
      <header className="sticky top-0 z-30 flex items-center justify-between border-b border-slate-800 bg-slate-950/90 px-5 py-3 backdrop-blur-sm">
        <div className="flex items-center gap-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-cyan-500/20 text-cyan-400">
            <Activity className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-sm font-bold tracking-tight text-slate-100">
              Llamad GPU Cluster Manager
            </h1>
            <p className="text-[11px] text-slate-400">llama-server & rpc-server control plane</p>
          </div>
          <div className="ml-2 hidden sm:block">
            <StatusBadge status={sseState} />
          </div>
        </div>

        <button
          type="button"
          onClick={() => openNewDeployment()}
          className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-3.5 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400"
        >
          <Plus className="h-4 w-4" />
          Nuevo Despliegue
        </button>
      </header>

      <div className="flex flex-1 flex-col md:flex-row">
        {/* Sidebar */}
        <aside className="border-b border-slate-800 bg-slate-900/40 p-3 md:w-56 md:border-r md:border-b-0">
          <nav aria-label="Navegación principal" className="flex gap-1 md:flex-col">
            {navItems.map((item) => {
              const Icon = item.icon;
              const active = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setActiveTab(item.id)}
                  className={`flex items-center justify-between rounded-lg px-3 py-2 text-xs font-medium transition ${
                    active
                      ? 'bg-cyan-500/15 text-cyan-300 border border-cyan-500/30'
                      : 'text-slate-300 hover:bg-slate-800/70 border border-transparent'
                  }`}
                >
                  <span className="flex items-center gap-2.5">
                    <Icon className="h-4 w-4" />
                    {item.label}
                  </span>
                  <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-400">
                    {item.count}
                  </span>
                </button>
              );
            })}
          </nav>
        </aside>

        {/* Main Content */}
        <main className="flex-1 p-5 lg:p-7">
          {loading ? (
            <p className="text-sm text-slate-400">Cargando estado del clúster...</p>
          ) : activeTab === 'nodes' ? (
            <NodesView
              nodes={nodes}
              onRegisterNode={handleRegisterNode}
              onDeleteNode={handleDeleteNode}
              onRpcAction={handleRpcAction}
              onOpenLogs={(node) =>
                setLogTarget({
                  title: `rpc-server — ${node.name}`,
                  subtitle: `${node.host}:${node.rpcPort}`,
                  url: apiClient.nodeRpcLogsUrl(node.id),
                })
              }
            />
          ) : activeTab === 'deployments' ? (
            <DeploymentsView
              deployments={deployments}
              onStop={handleStopDeployment}
              onRestart={handleRestartDeployment}
              onDelete={handleDeleteDeployment}
              onOpenLogs={(dep) =>
                setLogTarget({
                  title: `llama-server — ${dep.name}`,
                  subtitle: dep.endpointUrl ?? `:${dep.config.port}`,
                  url: apiClient.deploymentLogsUrl(dep.id),
                })
              }
              onOpenNewDeployment={() => openNewDeployment()}
            />
          ) : activeTab === 'models' ? (
            <ModelsView
              models={models}
              onScan={handleScanModels}
              onDeployModel={(model) => openNewDeployment({ modelPath: model.path })}
            />
          ) : (
            <PresetsView
              presets={presets}
              onLoadPreset={(preset) => openNewDeployment({ preset })}
              onUpdatePreset={handleUpdatePreset}
              onDeletePreset={handleDeletePreset}
            />
          )}
        </main>
      </div>

      {/* Global Toasts */}
      {toasts.length > 0 && (
        <div className="fixed right-4 bottom-4 z-50 flex flex-col gap-2">
          {toasts.map((t) => (
            <div
              key={t.id}
              role="status"
              className={`flex items-center gap-3 rounded-lg border px-4 py-2.5 text-xs shadow-lg ${
                t.kind === 'error'
                  ? 'border-rose-500/40 bg-rose-950/95 text-rose-200'
                  : 'border-cyan-500/30 bg-slate-900/95 text-slate-100'
              }`}
            >
              <span>{t.text}</span>
              <button
                type="button"
                aria-label="Descartar notificación"
                onClick={() => setToasts((prev) => prev.filter((x) => x.id !== t.id))}
                className="text-slate-400 hover:text-slate-100"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Modals & Drawers */}
      <NewDeploymentModal
        open={newDeployOpen}
        nodes={nodes}
        models={models}
        presets={presets}
        initialModelPath={deployModelPath}
        initialPreset={deployPreset}
        onClose={() => setNewDeployOpen(false)}
        onLaunch={handleLaunchDeployment}
        onSavePreset={handleSavePreset}
      />

      <LogDrawer
        title={logTarget?.title ?? ''}
        subtitle={logTarget?.subtitle}
        streamUrl={logTarget?.url ?? null}
        onClose={() => setLogTarget(null)}
      />
    </div>
  );
}
