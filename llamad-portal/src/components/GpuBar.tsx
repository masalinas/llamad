import { Cpu, Flame } from 'lucide-react';
import type { GpuTelemetry } from '../api/types';

interface GpuBarProps {
  gpu: GpuTelemetry;
}

export function GpuBar({ gpu }: GpuBarProps) {
  const usedGb = (gpu.vramUsedMb / 1024).toFixed(1);
  const totalGb = (gpu.vramTotalMb / 1024).toFixed(1);
  const pct =
    gpu.vramTotalMb > 0 ? Math.min(100, Math.round((gpu.vramUsedMb / gpu.vramTotalMb) * 100)) : 0;

  const barColor =
    pct >= 90 ? 'bg-rose-500' : pct >= 70 ? 'bg-amber-400' : 'bg-cyan-400';

  return (
    <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-3">
      <div className="mb-1.5 flex items-center justify-between gap-2 text-xs">
        <span className="font-medium text-slate-200 truncate">
          GPU {gpu.index}: {gpu.name}
        </span>
        <div className="flex items-center gap-3 text-slate-400 shrink-0 font-mono">
          <span className="inline-flex items-center gap-1" title="GPU Utilization">
            <Cpu className="h-3.5 w-3.5 text-cyan-400" />
            {Math.round(gpu.utilizationPct)}%
          </span>
          <span className="inline-flex items-center gap-1" title="Temperature">
            <Flame className="h-3.5 w-3.5 text-amber-400" />
            {Math.round(gpu.temperatureC)}°C
          </span>
        </div>
      </div>

      <div className="h-2 w-full overflow-hidden rounded-full bg-slate-800">
        <div
          className={`h-full transition-all duration-300 ${barColor}`}
          style={{ width: `${pct}%` }}
        />
      </div>

      <div className="mt-1 flex justify-between text-[11px] font-mono text-slate-400">
        <span>
          VRAM: {usedGb} / {totalGb} GB
        </span>
        <span>{pct}%</span>
      </div>
    </div>
  );
}
