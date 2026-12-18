import { useEffect, useRef, useState } from 'react';
import { apiClient } from '../api/client';
import type {
  DeploymentStatusEvent,
  NodeMetricsEvent,
  NodeRpcStatusEvent,
} from '../api/types';

export type SseConnectionState = 'connecting' | 'live' | 'reconnecting';

export interface ClusterEventHandlers {
  onNodeMetrics?: (event: NodeMetricsEvent) => void;
  onNodeRpcStatus?: (event: NodeRpcStatusEvent) => void;
  onDeploymentStatus?: (event: DeploymentStatusEvent) => void;
  onReconnect?: () => void;
}

export function useClusterEvents(handlers: ClusterEventHandlers, enabled = true): SseConnectionState {
  const [state, setState] = useState<SseConnectionState>('connecting');
  const handlersRef = useRef(handlers);
  handlersRef.current = handlers;
  const hadConnectionRef = useRef(false);

  useEffect(() => {
    if (!enabled || typeof EventSource === 'undefined') {
      return;
    }

    setState('connecting');
    const es = new EventSource(apiClient.eventsUrl());

    const handleOpen = () => {
      setState('live');
      if (hadConnectionRef.current) {
        handlersRef.current.onReconnect?.();
      }
      hadConnectionRef.current = true;
    };

    const handleError = () => {
      setState('reconnecting');
    };

    const handleNodeMetrics = (ev: MessageEvent<string>) => {
      try {
        const payload = JSON.parse(ev.data) as NodeMetricsEvent;
        handlersRef.current.onNodeMetrics?.(payload);
      } catch {
        // Ignore malformed SSE frame
      }
    };

    const handleNodeRpcStatus = (ev: MessageEvent<string>) => {
      try {
        const payload = JSON.parse(ev.data) as NodeRpcStatusEvent;
        handlersRef.current.onNodeRpcStatus?.(payload);
      } catch {
        // Ignore malformed SSE frame
      }
    };

    const handleDeploymentStatus = (ev: MessageEvent<string>) => {
      try {
        const payload = JSON.parse(ev.data) as DeploymentStatusEvent;
        handlersRef.current.onDeploymentStatus?.(payload);
      } catch {
        // Ignore malformed SSE frame
      }
    };

    es.addEventListener('open', handleOpen);
    es.addEventListener('error', handleError);
    es.addEventListener('node.metrics', handleNodeMetrics as EventListener);
    es.addEventListener('node.rpc_status', handleNodeRpcStatus as EventListener);
    es.addEventListener('deployment.status', handleDeploymentStatus as EventListener);

    return () => {
      es.close();
    };
  }, [enabled]);

  return state;
}
