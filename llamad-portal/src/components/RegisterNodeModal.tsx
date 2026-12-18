import { useState, type FormEvent } from 'react';
import { Server, X } from 'lucide-react';
import type { CreateNodeRequest } from '../api/types';

interface RegisterNodeModalProps {
  open: boolean;
  onClose: () => void;
  onSubmit: (payload: CreateNodeRequest) => Promise<void>;
}

export function RegisterNodeModal({ open, onClose, onSubmit }: RegisterNodeModalProps) {
  const [name, setName] = useState('');
  const [host, setHost] = useState('');
  const [agentPort, setAgentPort] = useState(9090);
  const [rpcPort, setRpcPort] = useState(50052);
  const [isLocal, setIsLocal] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  const handleSubmit = async (ev: FormEvent) => {
    ev.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await onSubmit({
        name: name.trim(),
        host: host.trim(),
        agentPort: Number(agentPort),
        rpcPort: Number(rpcPort),
        isLocal,
      });
      setName('');
      setHost('');
      setAgentPort(9090);
      setRpcPort(50052);
      setIsLocal(false);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al registrar el nodo');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-xs"
      role="dialog"
      aria-label="Registrar nodo GPU"
    >
      <div className="w-full max-w-md rounded-xl border border-slate-800 bg-slate-900 shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
          <div className="flex items-center gap-2.5">
            <Server className="h-5 w-5 text-cyan-400" />
            <h2 className="text-base font-semibold text-slate-100">Registrar nodo GPU</h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar"
            className="rounded-md p-1 text-slate-400 hover:bg-slate-800 hover:text-slate-100"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4 p-5">
          {error && (
            <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">
              {error}
            </div>
          )}

          <div>
            <label htmlFor="node-name" className="mb-1 block text-xs font-medium text-slate-300">
              Nombre
            </label>
            <input
              id="node-name"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="ameno.edv.uniovi.es"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-cyan-500 focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="node-host" className="mb-1 block text-xs font-medium text-slate-300">
              Host / IP
            </label>
            <input
              id="node-host"
              required
              value={host}
              onChange={(e) => setHost(e.target.value)}
              placeholder="ameno.edv.uniovi.es"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 font-mono focus:border-cyan-500 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label htmlFor="agent-port" className="mb-1 block text-xs font-medium text-slate-300">
                Puerto Agente
              </label>
              <input
                id="agent-port"
                type="number"
                min={1}
                max={65535}
                required
                value={agentPort}
                onChange={(e) => setAgentPort(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 font-mono focus:border-cyan-500 focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="rpc-port" className="mb-1 block text-xs font-medium text-slate-300">
                Puerto RPC
              </label>
              <input
                id="rpc-port"
                type="number"
                min={1}
                max={65535}
                required
                value={rpcPort}
                onChange={(e) => setRpcPort(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 font-mono focus:border-cyan-500 focus:outline-none"
              />
            </div>
          </div>

          <label className="flex items-center gap-2 text-sm text-slate-300">
            <input
              type="checkbox"
              checked={isLocal}
              onChange={(e) => setIsLocal(e.target.checked)}
              className="h-4 w-4 rounded border-slate-700 bg-slate-950 accent-cyan-500"
            />
            Es el nodo coordinador local (`isLocal`)
          </label>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-700 bg-slate-800 px-3.5 py-2 text-xs font-medium text-slate-200 hover:bg-slate-700"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
            >
              {submitting ? 'Guardando...' : 'Registrar nodo'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
