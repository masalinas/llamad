import { useEffect, useState } from 'react';
import type { LogLineEvent } from '../api/types';

const MAX_LOG_LINES = 1000;

export interface LogStreamState {
  lines: LogLineEvent[];
  status: 'idle' | 'connecting' | 'streaming' | 'error';
  clear: () => void;
}

export function useLogStream(url: string | null): LogStreamState {
  const [lines, setLines] = useState<LogLineEvent[]>([]);
  const [status, setStatus] = useState<LogStreamState['status']>('idle');

  useEffect(() => {
    if (!url || typeof EventSource === 'undefined') {
      setStatus('idle');
      return;
    }

    setLines([]);
    setStatus('connecting');
    const es = new EventSource(url);

    const handleOpen = () => setStatus('streaming');
    const handleError = () => setStatus('error');
    const handleLog = (ev: MessageEvent<string>) => {
      try {
        const parsed = JSON.parse(ev.data) as LogLineEvent;
        setLines((prev) => {
          const next = [...prev, parsed];
          return next.length > MAX_LOG_LINES ? next.slice(next.length - MAX_LOG_LINES) : next;
        });
      } catch {
        // Ignore malformed log event
      }
    };

    es.addEventListener('open', handleOpen);
    es.addEventListener('error', handleError);
    es.addEventListener('log', handleLog as EventListener);

    return () => {
      es.close();
    };
  }, [url]);

  return {
    lines,
    status,
    clear: () => setLines([]),
  };
}
