import { useState } from 'react';
import { Play, Plus, RotateCw, Server, Square, Terminal, Trash2 } from 'lucide-react';
import type { CreateNodeRequest, Node } from '../api/types';
import { GpuBar } from '../components/GpuBar';
import { RegisterNodeModal } from '../components/RegisterNodeModal';
import { StatusBadge } from '../components/StatusBadge';

interface NodesViewProps {
  nodes: Node[];
  onRegisterNode: (payload: CreateNodeRequest) => Promise<void>;
  onDeleteNode: (id: string) => Promise<void>;
  onRpcAction: (id: string, action: 'start' | 'stop' | 'restart') => Promise<void>;
  onOpenLogs: (node: Node) => void;
}

export function NodesView({
  nodes,
  onRegisterNode,
  onDeleteNode,
  onRpcAction,
  onOpenLogs,
}: NodesViewProps) {
  const [modalOpen, setModalOpen] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);

  const runRpc = async (id: string, action: 'start' | 'stop' | 'restart') => {
    setBusyId(id);
    try {
      await onRpcAction(id, action);
    } finally {
      setBusyId(null);
    }
  };

  return (
    <section className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-100">GPU Cluster Nodes</h2>
          <p className="text-xs text-slate-400">
            Real-time NVIDIA telemetry and per-node `rpc-server` process control.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setModalOpen(true)}
          className="inline-flex items-center gap-2 rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-3.5 py-2 text-xs font-medium text-cyan-200 hover:bg-cyan-500/25"
        >
          <Plus className="h-4 w-4" />
          Register Node
        </button>
      </div>

      {nodes.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-800 bg-slate-900/40 p-10 text-center">
          <Server className="mx-auto mb-3 h-8 w-8 text-slate-600" />
          <p className="text-sm text-slate-300">No GPU nodes registered.</p>
          <p className="mt-1 text-xs text-slate-500">
            Register the local coordinator or a remote node such as ameno.edv.uniovi.es.
          </p>
        </div>
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {nodes.map((node) => {
            const isBusy = busyId === node.id;
            const rpcRunning = node.rpc.status === 'running';
            return (
              <article
                key={node.id}
                className="flex flex-col justify-between rounded-xl border border-slate-800 bg-slate-900/60 p-5"
              >
                <div className="space-y-4">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <h3 className="truncate text-sm font-semibold text-slate-100">
                          {node.name}
                        </h3>
                        {node.isLocal && (
                          <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 text-[10px] font-medium uppercase text-cyan-300">
                            Local
                          </span>
                        )}
                      </div>
                      <p className="mt-0.5 text-xs font-mono text-slate-400">
                        {node.host}:{node.rpcPort} (agent :{node.agentPort})
                      </p>
                    </div>
                    <StatusBadge status={node.status} />
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-800/80 bg-slate-950/60 px-3 py-2 text-xs">
                    <div className="flex items-center gap-2">
                      <span className="text-slate-400">rpc-server:</span>
                      <StatusBadge status={node.rpc.status} />
                      {node.rpc.pid && (
                        <span className="font-mono text-slate-500">PID {node.rpc.pid}</span>
                      )}
                    </div>
                    <div className="flex items-center gap-1.5">
                      {!rpcRunning ? (
                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() => runRpc(node.id, 'start')}
                          className="inline-flex items-center gap-1 rounded-md bg-emerald-500/20 px-2.5 py-1 text-xs font-medium text-emerald-300 hover:bg-emerald-500/30 disabled:opacity-50"
                        >
                          <Play className="h-3 w-3" />
                          Start
                        </button>
                      ) : (
                        <>
                          <button
                            type="button"
                            disabled={isBusy}
                            onClick={() => runRpc(node.id, 'restart')}
                            className="inline-flex items-center gap-1 rounded-md bg-amber-500/20 px-2 py-1 text-xs font-medium text-amber-300 hover:bg-amber-500/30 disabled:opacity-50"
                          >
                            <RotateCw className="h-3 w-3" />
                            Restart
                          </button>
                          <button
                            type="button"
                            disabled={isBusy}
                            onClick={() => runRpc(node.id, 'stop')}
                            className="inline-flex items-center gap-1 rounded-md bg-rose-500/20 px-2 py-1 text-xs font-medium text-rose-300 hover:bg-rose-500/30 disabled:opacity-50"
                          >
                            <Square className="h-3 w-3" />
                            Stop
                          </button>
                        </>
                      )}
                      <button
                        type="button"
                        onClick={() => onOpenLogs(node)}
                        className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-900 px-2 py-1 text-xs text-slate-300 hover:bg-slate-800"
                      >
                        <Terminal className="h-3 w-3" />
                        Logs
                      </button>
                    </div>
                  </div>

                  <div className="space-y-2">
                    {node.gpus.length === 0 ? (
                      <p className="text-xs text-slate-500">No GPU telemetry available.</p>
                    ) : (
                      node.gpus.map((gpu) => <GpuBar key={gpu.index} gpu={gpu} />)
                    )}
                  </div>
                </div>

                <div className="mt-4 flex justify-end border-t border-slate-800/80 pt-3">
                  <button
                    type="button"
                    onClick={() => onDeleteNode(node.id)}
                    className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs text-slate-400 hover:bg-rose-500/15 hover:text-rose-300"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Remove node
                  </button>
                </div>
              </article>
            );
          })}
        </div>
      )}

      <RegisterNodeModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        onSubmit={onRegisterNode}
      />
    </section>
  );
}
