import { useState } from 'react';
import { Check, Copy, Cpu, ExternalLink, RotateCw, Square, Terminal, Trash2 } from 'lucide-react';
import type { Deployment } from '../api/types';
import { StatusBadge } from '../components/StatusBadge';

interface DeploymentsViewProps {
  deployments: Deployment[];
  onStop: (id: string) => Promise<void>;
  onRestart: (id: string) => Promise<void>;
  onDelete: (id: string) => Promise<void>;
  onOpenLogs: (dep: Deployment) => void;
  onOpenNewDeployment: () => void;
}

const ACTIVE_STATES = new Set(['starting', 'loading_model', 'running', 'stopping']);

export function DeploymentsView({
  deployments,
  onStop,
  onRestart,
  onDelete,
  onOpenLogs,
  onOpenNewDeployment,
}: DeploymentsViewProps) {
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  const handleCopy = async (dep: Deployment) => {
    if (!dep.endpointUrl) return;
    try {
      await navigator.clipboard?.writeText(dep.endpointUrl);
      setCopiedId(dep.id);
      setTimeout(() => setCopiedId((cur) => (cur === dep.id ? null : cur)), 1800);
    } catch {
      // Clipboard may be unavailable in non-secure contexts
    }
  };

  const runAction = async (id: string, fn: (id: string) => Promise<void>) => {
    setBusyId(id);
    try {
      await fn(id);
    } finally {
      setBusyId(null);
    }
  };

  return (
    <section className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-100">Despliegues llama-server</h2>
          <p className="text-xs text-slate-400">
            Instancias activas e históricas con estado en vivo, logs SSE y enlace al endpoint.
          </p>
        </div>
        <button
          type="button"
          onClick={onOpenNewDeployment}
          className="rounded-lg bg-cyan-500 px-3.5 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400"
        >
          + Nuevo Despliegue
        </button>
      </div>

      {deployments.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-800 bg-slate-900/40 p-10 text-center">
          <Cpu className="mx-auto mb-3 h-8 w-8 text-slate-600" />
          <p className="text-sm text-slate-300">No hay despliegues creados todavía.</p>
          <p className="mt-1 text-xs text-slate-500">
            Lanza un modelo distribuido con el botón "+ Nuevo Despliegue".
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {deployments.map((dep) => {
            const active = ACTIVE_STATES.has(dep.status);
            const busy = busyId === dep.id;
            const splitSummary = dep.config.nodes
              .map((n) => `${n.nodeId} (${n.tensorSplit})`)
              .join(' + ');

            return (
              <article
                key={dep.id}
                className="rounded-xl border border-slate-800 bg-slate-900/60 p-5"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="space-y-1 min-w-0">
                    <div className="flex flex-wrap items-center gap-2.5">
                      <h3 className="text-base font-semibold text-slate-100">{dep.name}</h3>
                      <StatusBadge status={dep.status} />
                      <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-xs text-cyan-300">
                        :{dep.config.port}
                      </span>
                      {dep.pid && (
                        <span className="font-mono text-xs text-slate-500">PID {dep.pid}</span>
                      )}
                    </div>
                    <p className="truncate font-mono text-xs text-slate-400">
                      {dep.config.modelPath}
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    {dep.endpointUrl && (
                      <>
                        <button
                          type="button"
                          onClick={() => handleCopy(dep)}
                          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200 hover:bg-slate-800"
                        >
                          {copiedId === dep.id ? (
                            <>
                              <Check className="h-3.5 w-3.5 text-emerald-400" />
                              Copiado
                            </>
                          ) : (
                            <>
                              <Copy className="h-3.5 w-3.5" />
                              Copiar URL
                            </>
                          )}
                        </button>
                        <a
                          href={dep.endpointUrl}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-cyan-300 hover:bg-slate-800"
                        >
                          <ExternalLink className="h-3.5 w-3.5" />
                          Endpoint
                        </a>
                      </>
                    )}

                    <button
                      type="button"
                      onClick={() => onOpenLogs(dep)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-200 hover:bg-slate-800"
                    >
                      <Terminal className="h-3.5 w-3.5" />
                      Logs
                    </button>

                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => runAction(dep.id, onRestart)}
                      className="inline-flex items-center gap-1 rounded-lg bg-amber-500/20 px-2.5 py-1.5 text-xs font-medium text-amber-300 hover:bg-amber-500/30 disabled:opacity-50"
                    >
                      <RotateCw className="h-3.5 w-3.5" />
                      Reiniciar
                    </button>

                    {active ? (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => runAction(dep.id, onStop)}
                        className="inline-flex items-center gap-1 rounded-lg bg-rose-500/20 px-2.5 py-1.5 text-xs font-medium text-rose-300 hover:bg-rose-500/30 disabled:opacity-50"
                      >
                        <Square className="h-3.5 w-3.5" />
                        Detener
                      </button>
                    ) : (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => runAction(dep.id, onDelete)}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-rose-300 hover:bg-rose-500/15 disabled:opacity-50"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                        Eliminar
                      </button>
                    )}
                  </div>
                </div>

                <div className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-xs text-slate-400">
                  <span>
                    Contexto: <strong className="font-mono text-slate-200">{dep.config.contextSize}</strong>
                  </span>
                  <span>
                    KV: <strong className="font-mono text-slate-200">{dep.config.cacheTypeK}/{dep.config.cacheTypeV}</strong>
                  </span>
                  <span>
                    Split ({dep.config.splitMode}): <strong className="font-mono text-slate-200">{splitSummary}</strong>
                  </span>
                  <span>
                    NGL: <strong className="font-mono text-slate-200">{dep.config.gpuLayers}</strong>
                  </span>
                </div>

                {dep.errorMessage && (
                  <div className="mt-3 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">
                    {dep.errorMessage}
                  </div>
                )}
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
