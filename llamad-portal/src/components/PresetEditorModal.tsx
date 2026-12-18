import { useEffect, useState, type FormEvent } from 'react';
import { Bookmark, X } from 'lucide-react';
import type { Preset, PresetInput } from '../api/types';

interface PresetEditorModalProps {
  preset: Preset | null;
  onClose: () => void;
  onSave: (id: string, payload: PresetInput) => Promise<void>;
}

export function PresetEditorModal({ preset, onClose, onSave }: PresetEditorModalProps) {
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [port, setPort] = useState(8081);
  const [contextSize, setContextSize] = useState(8192);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (preset) {
      setName(preset.name);
      setDescription(preset.description ?? '');
      setPort(preset.config.port);
      setContextSize(preset.config.contextSize);
      setError(null);
    }
  }, [preset]);

  if (!preset) return null;

  const handleSubmit = async (ev: FormEvent) => {
    ev.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await onSave(preset.id, {
        name: name.trim(),
        description: description.trim() || null,
        config: {
          ...preset.config,
          port: Number(port),
          contextSize: Number(contextSize),
        },
      });
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al actualizar el preset');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-xs"
      role="dialog"
      aria-label="Editar preset"
    >
      <div className="w-full max-w-md rounded-xl border border-slate-800 bg-slate-900 shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
          <div className="flex items-center gap-2">
            <Bookmark className="h-5 w-5 text-cyan-400" />
            <h2 className="text-base font-semibold text-slate-100">Editar preset</h2>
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
            <label htmlFor="preset-edit-name" className="mb-1 block text-xs font-medium text-slate-300">
              Nombre del preset
            </label>
            <input
              id="preset-edit-name"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-cyan-500 focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="preset-edit-desc" className="mb-1 block text-xs font-medium text-slate-300">
              Descripción
            </label>
            <input
              id="preset-edit-desc"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-cyan-500 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label htmlFor="preset-edit-port" className="mb-1 block text-xs font-medium text-slate-300">
                Puerto
              </label>
              <input
                id="preset-edit-port"
                type="number"
                min={1}
                max={65535}
                value={port}
                onChange={(e) => setPort(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 font-mono focus:border-cyan-500 focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="preset-edit-ctx" className="mb-1 block text-xs font-medium text-slate-300">
                Contexto (-c)
              </label>
              <input
                id="preset-edit-ctx"
                type="number"
                min={128}
                value={contextSize}
                onChange={(e) => setContextSize(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 font-mono focus:border-cyan-500 focus:outline-none"
              />
            </div>
          </div>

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
              {submitting ? 'Guardando...' : 'Guardar cambios'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
