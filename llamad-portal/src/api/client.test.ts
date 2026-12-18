import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiClientError, apiClient } from './client';

describe('apiClient', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('lists nodes from /api/v1/nodes', async () => {
    const mockNodes = [
      {
        id: 'node-ameno',
        name: 'ameno.edv.uniovi.es',
        host: 'ameno.edv.uniovi.es',
        agentPort: 9090,
        rpcPort: 50052,
        isLocal: false,
        status: 'online',
        rpc: { status: 'running', pid: 14821, startedAt: '2026-12-18T18:10:00Z' },
        gpus: [],
      },
    ];
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify(mockNodes), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        }),
      ),
    );

    const nodes = await apiClient.listNodes();
    expect(nodes).toHaveLength(1);
    expect(nodes[0].id).toBe('node-ameno');
  });

  it('parses 409 PORT_IN_USE and 502 AGENT_UNREACHABLE ErrorEnvelope into ApiClientError', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            error: {
              code: 'PORT_IN_USE',
              message: 'El puerto 8081 ya esta ocupado.',
              details: { port: 8081 },
            },
          }),
          { status: 409, headers: { 'Content-Type': 'application/json' } },
        ),
      ),
    );

    await expect(apiClient.listDeployments()).rejects.toMatchObject({
      name: 'ApiClientError',
      status: 409,
      code: 'PORT_IN_USE',
      message: 'El puerto 8081 ya esta ocupado.',
    });

    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            error: {
              code: 'AGENT_UNREACHABLE',
              message: 'Agent unreachable',
              details: { nodeId: 'node-ameno' },
            },
          }),
          { status: 502, headers: { 'Content-Type': 'application/json' } },
        ),
      ),
    );

    try {
      await apiClient.startNodeRpc('node-ameno');
      expect.fail('Expected ApiClientError');
    } catch (err) {
      expect(err).toBeInstanceOf(ApiClientError);
      expect((err as ApiClientError).status).toBe(502);
      expect((err as ApiClientError).code).toBe('AGENT_UNREACHABLE');
    }
  });
});
