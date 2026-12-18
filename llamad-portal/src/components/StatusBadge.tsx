interface StatusBadgeProps {
  status: string;
}

const STYLE_MAP: Record<string, string> = {
  online: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
  running: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
  live: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
  streaming: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
  loading_model: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
  starting: 'bg-cyan-500/15 text-cyan-300 border-cyan-500/30',
  stopping: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
  degraded: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
  reconnecting: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
  stopped: 'bg-slate-700/50 text-slate-300 border-slate-600/60',
  offline: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
  error: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
};

export function StatusBadge({ status }: StatusBadgeProps) {
  const classes =
    STYLE_MAP[status] ?? 'bg-slate-700/50 text-slate-300 border-slate-600/60';
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium uppercase tracking-wide ${classes}`}
    >
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {status.replace('_', ' ')}
    </span>
  );
}
