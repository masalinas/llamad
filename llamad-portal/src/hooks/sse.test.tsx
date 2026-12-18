import { act, renderHook } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { useClusterEvents } from './useClusterEvents';
import { useLogStream } from './useLogStream';

class MockEventSource {
  static instances: MockEventSource[] = [];
  url: string;
  closed = false;
  listeners: Record<string, Array<(ev: MessageEvent) => void>> = {};

  constructor(url: string) {
    this.url = url;
    MockEventSource.instances.push(this);
  }

  addEventListener(type: string, cb: (ev: MessageEvent) => void) {
    this.listeners[type] = this.listeners[type] ?? [];
    this.listeners[type].push(cb);
  }

  emit(type: string, data?: unknown) {
    const ev = { data: data !== undefined ? JSON.stringify(data) : '' } as MessageEvent;
    for (const cb of this.listeners[type] ?? []) {
      cb(ev);
    }
  }

  close() {
    this.closed = true;
  }
}

describe('SSE hooks', () => {
  beforeEach(() => {
    MockEventSource.instances = [];
    vi.stubGlobal('EventSource', MockEventSource as unknown as typeof EventSource);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('useClusterEvents dispatches node.metrics, node.rpc_status, deployment.status and closes on unmount', () => {
    const onNodeMetrics = vi.fn();
    const onNodeRpcStatus = vi.fn();
    const onDeploymentStatus = vi.fn();

    const { result, unmount } = renderHook(() =>
      useClusterEvents({ onNodeMetrics, onNodeRpcStatus, onDeploymentStatus }),
    );

    const es = MockEventSource.instances[0];
    expect(es.url).toBe('/api/v1/events');

    act(() => {
      es.emit('open');
      es.emit('node.metrics', { nodeId: 'n1', status: 'online', timestamp: '2026-12-18T18:00:00Z', gpus: [] });
      es.emit('node.rpc_status', {
        nodeId: 'n1',
        timestamp: '2026-12-18T18:00:01Z',
        rpc: { status: 'running', pid: 100, startedAt: '2026-12-18T18:00:00Z' },
      });
      es.emit('deployment.status', {
        deploymentId: 'd1',
        status: 'running',
        pid: 200,
        timestamp: '2026-12-18T18:00:02Z',
        errorMessage: null,
      });
    });

    expect(result.current).toBe('live');
    expect(onNodeMetrics).toHaveBeenCalledTimes(1);
    expect(onNodeRpcStatus).toHaveBeenCalledTimes(1);
    expect(onDeploymentStatus).toHaveBeenCalledTimes(1);

    unmount();
    expect(es.closed).toBe(true);
  });

  it('useLogStream collects log events and closes on unmount', () => {
    const { result, unmount } = renderHook(() => useLogStream('/api/v1/deployments/d1/logs?tail=100'));
    const es = MockEventSource.instances[0];

    act(() => {
      es.emit('open');
      es.emit('log', { timestamp: '2026-12-18T18:00:00Z', stream: 'stdout', line: 'server ready' });
    });

    expect(result.current.status).toBe('streaming');
    expect(result.current.lines).toHaveLength(1);
    expect(result.current.lines[0].line).toBe('server ready');

    unmount();
    expect(es.closed).toBe(true);
  });
});
