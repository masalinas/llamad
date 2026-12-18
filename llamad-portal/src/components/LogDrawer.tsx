import { useEffect, useRef, useState } from 'react';
import { Pause, Play, Terminal, Trash2, X } from 'lucide-react';
import { useLogStream } from '../hooks/useLogStream';
import { StatusBadge } from './StatusBadge';

interface LogDrawerProps {
  title: string;
  subtitle?: string;
  streamUrl: string | null;
  onClose: () => void;
}

export function LogDrawer({ title, subtitle, streamUrl, onClose }: LogDrawerProps) {
  const { lines, status, clear } = useLogStream(streamUrl);
  const [autoScroll, setAutoScroll] = useState(true);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (autoScroll && bottomRef.current && typeof bottomRef.current.scrollIntoView === 'function') {
      bottomRef.current.scrollIntoView({ behavior: 'auto' });
    }
  }, [lines, autoScroll]);

  if (!streamUrl) {
    return null;
  }

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-xs"
      role="dialog"
      aria-label={`Logs: ${title}`}
    >
      <div className="flex h-full w-full max-w-3xl flex-col border-l border-slate-800 bg-slate-950 shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-3.5">
          <div className="flex items-center gap-3 min-w-0">
            <Terminal className="h-5 w-5 text-cyan-400 shrink-0" />
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <h2 className="truncate text-sm font-semibold text-slate-100">{title}</h2>
                <StatusBadge status={status} />
              </div>
              {subtitle && <p className="truncate text-xs text-slate-400 font-mono">{subtitle}</p>}
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setAutoScroll((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded-md border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-200 hover:bg-slate-800"
            >
              {autoScroll ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
              {autoScroll ? 'Pausar scroll' : 'Auto-scroll'}
            </button>
            <button
              type="button"
              onClick={clear}
              className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-300 hover:bg-slate-800"
              title="Limpiar vista"
            >
              <Trash2 className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={onClose}
              aria-label="Cerrar logs"
              className="rounded-md p-1.5 text-slate-400 hover:bg-slate-800 hover:text-slate-100"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto bg-slate-950 p-4 font-mono text-xs leading-relaxed">
          {lines.length === 0 ? (
            <p className="text-slate-500">Esperando líneas de log desde el servidor...</p>
          ) : (
            lines.map((entry, idx) => (
              <div
                key={`${entry.timestamp}-${idx}`}
                className={`whitespace-pre-wrap break-all py-0.5 ${
                  entry.stream === 'stderr' ? 'text-amber-300' : 'text-slate-200'
                }`}
              >
                <span className="mr-2 select-none text-slate-500">
                  {entry.timestamp.slice(11, 19)}
                </span>
                <span
                  className={`mr-2 select-none rounded px-1 text-[10px] uppercase ${
                    entry.stream === 'stderr'
                      ? 'bg-amber-500/20 text-amber-300'
                      : 'bg-slate-800 text-slate-400'
                  }`}
                >
                  {entry.stream}
                </span>
                {entry.line}
              </div>
            ))
          )}
          <div ref={bottomRef} />
        </div>
      </div>
    </div>
  );
}
