import { useState } from 'react';
import { HardDrive, RefreshCw, Rocket } from 'lucide-react';
import type { Model } from '../api/types';

interface ModelsViewProps {
  models: Model[];
  onScan: () => Promise<void>;
  onDeployModel: (model: Model) => void;
}

function formatSizeGb(bytes: number): string {
  return `${(bytes / 1024 ** 3).toFixed(2)} GB`;
}

function formatVramTooltip(model: Model): string {
  const est = model.vramEstimate;
  const sourceLabel = est.method === 'gguf' ? 'GGUF metadata' : 'heuristic';
  return `Weights: ${formatSizeGb(est.weightsBytes)} + KV Cache (${est.contextSize}, ${est.kvCacheType}): ${formatSizeGb(est.kvCacheBytes)} + Overhead: ${formatSizeGb(est.overheadBytes)} (${sourceLabel})`;
}

export function ModelsView({ models, onScan, onDeployModel }: ModelsViewProps) {
  const [scanning, setScanning] = useState(false);

  const handleScan = async () => {
    setScanning(true);
    try {
      await onScan();
    } finally {
      setScanning(false);
    }
  };

  return (
    <section className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-100">Local Model Catalog</h2>
          <p className="text-xs text-slate-400">
            Automatically resolved Ollama manifests/blobs alongside local `.gguf` files.
          </p>
        </div>
        <button
          type="button"
          disabled={scanning}
          onClick={handleScan}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-medium text-slate-200 hover:bg-slate-800 disabled:opacity-50"
        >
          <RefreshCw className={`h-4 w-4 ${scanning ? 'animate-spin' : ''}`} />
          {scanning ? 'Scanning...' : 'Scan models'}
        </button>
      </div>

      {models.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-800 bg-slate-900/40 p-10 text-center">
          <HardDrive className="mx-auto mb-3 h-8 w-8 text-slate-600" />
          <p className="text-sm text-slate-300">No local models found.</p>
          <p className="mt-1 text-xs text-slate-500">
            Click "Scan models" or check OLLAMA_MODELS_DIR / GGUF_MODELS_DIRS on the coordinator.
          </p>
        </div>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/60">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 bg-slate-900/90 text-slate-400">
              <tr>
                <th className="px-4 py-3 font-medium">Model</th>
                <th className="px-4 py-3 font-medium">Source</th>
                <th className="px-4 py-3 font-medium">Quantization</th>
                <th className="px-4 py-3 font-medium">Size</th>
                <th className="px-4 py-3 font-medium">Est. VRAM</th>
                <th className="px-4 py-3 font-medium text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {models.map((model) => (
                <tr key={model.id} className="hover:bg-slate-800/40">
                  <td className="px-4 py-3">
                    <div className="font-medium text-slate-100">{model.name}</div>
                    <div className="max-w-md truncate font-mono text-[11px] text-slate-500">
                      {model.path}
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${
                        model.source === 'ollama'
                          ? 'bg-indigo-500/20 text-indigo-300'
                          : 'bg-cyan-500/20 text-cyan-300'
                      }`}
                    >
                      {model.source}
                    </span>
                  </td>
                  <td className="px-4 py-3 font-mono text-slate-300">
                    {model.quantization ?? '—'}
                  </td>
                  <td className="px-4 py-3 font-mono text-slate-300">
                    {formatSizeGb(model.sizeBytes)}
                  </td>
                  <td
                    className="px-4 py-3 font-mono text-cyan-200 cursor-help"
                    title={formatVramTooltip(model)}
                  >
                    ~{formatSizeGb(model.estimatedVramBytes)}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <button
                      type="button"
                      onClick={() => onDeployModel(model)}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500/20 px-3 py-1.5 text-xs font-medium text-cyan-200 hover:bg-cyan-500/30"
                    >
                      <Rocket className="h-3.5 w-3.5" />
                      Deploy
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
