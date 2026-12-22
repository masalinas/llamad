import { useState } from 'react';
import { Bookmark, Pencil, Rocket, Trash2 } from 'lucide-react';
import type { Preset, PresetInput } from '../api/types';
import { PresetEditorModal } from '../components/PresetEditorModal';

interface PresetsViewProps {
  presets: Preset[];
  onLoadPreset: (preset: Preset) => void;
  onUpdatePreset: (id: string, payload: PresetInput) => Promise<void>;
  onDeletePreset: (id: string) => Promise<void>;
}

export function PresetsView({
  presets,
  onLoadPreset,
  onUpdatePreset,
  onDeletePreset,
}: PresetsViewProps) {
  const [editing, setEditing] = useState<Preset | null>(null);

  return (
    <section className="space-y-5">
      <div>
        <h2 className="text-lg font-semibold text-slate-100">Deployment Presets</h2>
        <p className="text-xs text-slate-400">
          Reusable profiles to relaunch `llama-server` configurations with a single click.
        </p>
      </div>

      {presets.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-800 bg-slate-900/40 p-10 text-center">
          <Bookmark className="mx-auto mb-3 h-8 w-8 text-slate-600" />
          <p className="text-sm text-slate-300">No presets saved yet.</p>
          <p className="mt-1 text-xs text-slate-500">
            Use "Save as Preset" from the "New Deployment" modal.
          </p>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {presets.map((preset) => (
            <article
              key={preset.id}
              className="flex flex-col justify-between rounded-xl border border-slate-800 bg-slate-900/60 p-5"
            >
              <div className="space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-semibold text-slate-100">{preset.name}</h3>
                    {preset.description && (
                      <p className="mt-0.5 text-xs text-slate-400">{preset.description}</p>
                    )}
                  </div>
                  <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-xs text-cyan-300">
                    :{preset.config.port}
                  </span>
                </div>

                <p className="truncate font-mono text-[11px] text-slate-500">
                  {preset.config.modelPath}
                </p>

                <div className="flex flex-wrap gap-3 text-xs text-slate-400">
                  <span>
                    Split: <strong className="font-mono text-slate-200">{preset.config.splitMode}</strong>
                  </span>
                  <span>
                    Ctx: <strong className="font-mono text-slate-200">{preset.config.contextSize}</strong>
                  </span>
                  <span>
                    KV: <strong className="font-mono text-slate-200">{preset.config.cacheTypeK}</strong>
                  </span>
                  <span>
                    Nodes: <strong className="font-mono text-slate-200">{preset.config.nodes.length}</strong>
                  </span>
                </div>
              </div>

              <div className="mt-4 flex items-center justify-between border-t border-slate-800/80 pt-3">
                <button
                  type="button"
                  onClick={() => onLoadPreset(preset)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500/20 px-3 py-1.5 text-xs font-medium text-cyan-200 hover:bg-cyan-500/30"
                >
                  <Rocket className="h-3.5 w-3.5" />
                  Load into deployment
                </button>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => setEditing(preset)}
                    aria-label={`Edit ${preset.name}`}
                    className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs text-slate-300 hover:bg-slate-800"
                  >
                    <Pencil className="h-3.5 w-3.5" />
                    Edit
                  </button>
                  <button
                    type="button"
                    onClick={() => onDeletePreset(preset.id)}
                    aria-label={`Delete ${preset.name}`}
                    className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs text-slate-400 hover:bg-rose-500/15 hover:text-rose-300"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Delete
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}

      <PresetEditorModal
        preset={editing}
        onClose={() => setEditing(null)}
        onSave={onUpdatePreset}
      />
    </section>
  );
}
