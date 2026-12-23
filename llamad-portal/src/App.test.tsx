import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { App } from './App';
import { ApiClientError, apiClient } from './api/client';
import type { Deployment, Model, Node, Preset } from './api/types';

class MockEventSource {
  static instances: MockEventSource[] = [];
  url: string;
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
    for (const cb of this.listeners[type] ?? []) cb(ev);
  }
  close() {}
}

const sampleNodes: Node[] = [
  {
    id: 'node-local',
    name: 'local',
    host: '127.0.0.1',
    agentPort: 9090,
    rpcPort: 50052,
    isLocal: true,
    status: 'online',
    rpc: { status: 'running', pid: 1001, startedAt: '2026-12-18T18:00:00Z' },
    gpus: [
      {
        index: 0,
        name: 'NVIDIA RTX 4090',
        vramTotalMb: 24576,
        vramUsedMb: 12288,
        vramFreeMb: 12288,
        temperatureC: 55,
        utilizationPct: 40,
      },
    ],
  },
  {
    id: 'node-ameno',
    name: 'ameno.edv.uniovi.es',
    host: 'ameno.edv.uniovi.es',
    agentPort: 9090,
    rpcPort: 50052,
    isLocal: false,
    status: 'online',
    rpc: { status: 'stopped', pid: null, startedAt: null },
    gpus: [],
  },
];

const sampleModels: Model[] = [
  {
    id: 'sha256-4824460d29f2',
    name: 'llama3.3:70b-q4_K_M',
    source: 'ollama',
    path: '/usr/share/ollama/.ollama/models/blobs/sha256-4824460d29f2',
    sizeBytes: 42518020096,
    quantization: 'Q4_K_M',
    estimatedVramBytes: 47143726284,
    vramEstimate: {
      weightsBytes: 42518020096,
      kvCacheBytes: 1426063360,
      overheadBytes: 3199642828,
      contextSize: 8192,
      kvCacheType: 'q8_0',
      method: 'gguf',
    },
  },
];

const sampleDeployments: Deployment[] = [
  {
    id: 'dep-01',
    name: 'llm-cluster-8081',
    status: 'loading_model',
    pid: 21940,
    endpointUrl: 'http://0.0.0.0:8081',
    command: 'llama-server -m ... --port 8081',
    args: ['llama-server'],
    config: {
      name: 'llm-cluster-8081',
      modelPath: sampleModels[0].path,
      host: '0.0.0.0',
      port: 8081,
      splitMode: 'layer',
      gpuLayers: 99,
      contextSize: 8192,
      flashAttention: 'on',
      cacheTypeK: 'q8_0',
      cacheTypeV: 'q8_0',
      nodes: [
        { nodeId: 'node-local', tensorSplit: 0.33 },
        { nodeId: 'node-ameno', tensorSplit: 0.67 },
      ],
      extraArgs: [],
    },
    createdAt: '2026-12-18T18:15:00Z',
    startedAt: '2026-12-18T18:15:01Z',
    stoppedAt: null,
    errorMessage: null,
  },
];

const samplePresets: Preset[] = [
  {
    id: 'preset-01',
    name: 'Llama 3.3 70B Dual',
    description: '33/67 split',
    config: sampleDeployments[0].config,
    createdAt: '2026-12-18T18:00:00Z',
    updatedAt: '2026-12-18T18:00:00Z',
  },
];

describe('Llamad Portal App', () => {
  beforeEach(() => {
    MockEventSource.instances = [];
    vi.stubGlobal('EventSource', MockEventSource as unknown as typeof EventSource);
    vi.spyOn(apiClient, 'listNodes').mockResolvedValue(sampleNodes);
    vi.spyOn(apiClient, 'listDeployments').mockResolvedValue(sampleDeployments);
    vi.spyOn(apiClient, 'listModels').mockResolvedValue(sampleModels);
    vi.spyOn(apiClient, 'listPresets').mockResolvedValue(samplePresets);
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it('switches across all 4 views and applies live SSE node.metrics and deployment.status updates', async () => {
    const user = userEvent.setup();
    render(<App />);

    expect(await screen.findByText(/NVIDIA RTX 4090/)).toBeInTheDocument();
    expect(screen.getByText(/VRAM: 12.0 \/ 24.0 GB/)).toBeInTheDocument();

    // Emit SSE node.metrics update
    const eventsEs = MockEventSource.instances.find((es) => es.url === '/api/v1/events')!;
    act(() => {
      eventsEs.emit('open');
      eventsEs.emit('node.metrics', {
        nodeId: 'node-local',
        status: 'online',
        timestamp: '2026-12-18T18:20:00Z',
        gpus: [
          {
            index: 0,
            name: 'NVIDIA RTX 4090',
            vramTotalMb: 24576,
            vramUsedMb: 18432,
            vramFreeMb: 6144,
            temperatureC: 66,
            utilizationPct: 88,
          },
        ],
      });
      eventsEs.emit('deployment.status', {
        deploymentId: 'dep-01',
        status: 'running',
        pid: 21940,
        timestamp: '2026-12-18T18:20:01Z',
        errorMessage: null,
      });
    });

    expect(await screen.findByText(/VRAM: 18.0 \/ 24.0 GB/)).toBeInTheDocument();

    // Switch to Deployments -> sees updated running status
    await user.click(screen.getByRole('button', { name: /Deployments/i }));
    expect(screen.getByText('llm-cluster-8081')).toBeInTheDocument();
    expect(screen.getByText('running')).toBeInTheDocument();

    // Switch to Models & Presets
    await user.click(screen.getByRole('button', { name: /Models/i }));
    expect(screen.getByText('llama3.3:70b-q4_K_M')).toBeInTheDocument();
    expect(screen.getByText('Est. VRAM')).toBeInTheDocument();
    const estVramCell = screen.getByText('~43.91 GB');
    expect(estVramCell).toBeInTheDocument();
    expect(estVramCell).toHaveAttribute(
      'title',
      'Weights: 39.60 GB + KV Cache (8192, q8_0): 1.33 GB + Overhead: 2.98 GB (GGUF metadata)',
    );

    await user.click(screen.getByRole('button', { name: /Presets/i }));
    expect(screen.getByText('Llama 3.3 70B Dual')).toBeInTheDocument();
  });

  it('shows AGENT_UNREACHABLE toast on failed rpc start and opens deployment logs SSE drawer', async () => {
    const user = userEvent.setup();
    vi.spyOn(apiClient, 'startNodeRpc').mockRejectedValue(
      new ApiClientError(502, 'AGENT_UNREACHABLE', 'Could not reach ameno.edv.uniovi.es:9090'),
    );
    const stopDepSpy = vi
      .spyOn(apiClient, 'stopDeployment')
      .mockResolvedValue({ ...sampleDeployments[0], status: 'stopped', pid: null });

    render(<App />);
    await screen.findByText('ameno.edv.uniovi.es');

    // Click Start on stopped remote node -> 502 error toast
    await user.click(screen.getByRole('button', { name: /^Start$/i }));
    expect(await screen.findByText(/AGENT_UNREACHABLE/)).toBeInTheDocument();

    // Go to Deployments, open Logs drawer, emit log line, and stop deployment
    await user.click(screen.getByRole('button', { name: /Deployments/i }));
    await user.click(screen.getByRole('button', { name: /Logs/i }));

    const logEs = MockEventSource.instances.find((es) => es.url.includes('/deployments/dep-01/logs'))!;
    act(() => {
      logEs.emit('open');
      logEs.emit('log', {
        timestamp: '2026-12-18T18:15:02Z',
        stream: 'stderr',
        line: 'main: HTTP server is listening on http://0.0.0.0:8081',
      });
    });

    expect(
      await screen.findByText(/HTTP server is listening on http:\/\/0\.0\.0\.0:8081/),
    ).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /Close logs/i }));
    await user.click(screen.getByRole('button', { name: /^Stop$/i }));
    expect(stopDepSpy).toHaveBeenCalledWith('dep-01');
  });

  it('previews command in NewDeploymentModal, adjusts tensorSplit, and surfaces 409 PORT_IN_USE inline', async () => {
    const user = userEvent.setup();
    const previewSpy = vi.spyOn(apiClient, 'previewDeploymentCommand').mockResolvedValue({
      command: 'llama-server -m /models/blob --rpc ameno.edv.uniovi.es:50052 -ts 0.33,0.67 --port 8081',
      args: ['llama-server'],
    });
    vi.spyOn(apiClient, 'createDeployment').mockRejectedValue(
      new ApiClientError(409, 'PORT_IN_USE', 'Port 8081 is already in use.'),
    );

    render(<App />);
    await screen.findByText(/NVIDIA RTX 4090/);

    await user.click(screen.getByRole('button', { name: /New Deployment/i }));

    // Adjust slider for local node
    const slider = screen.getByLabelText(/tensorSplit weight for local/i);
    fireEvent.change(slider, { target: { value: '0.33' } });

    await waitFor(() => {
      expect(previewSpy).toHaveBeenCalled();
    });
    expect(await screen.findByText(/llama-server -m \/models\/blob/)).toBeInTheDocument();

    // Launch -> 409 PORT_IN_USE keeps modal open and shows alert
    await user.click(screen.getByRole('button', { name: /Launch llama-server/i }));
    expect(await screen.findByRole('alert')).toHaveTextContent(/PORT_IN_USE/);
    expect(screen.getByRole('dialog', { name: /New llama-server deployment/i })).toBeInTheDocument();
  });

  it('rescans models and edits/deletes presets', async () => {
    const user = userEvent.setup();
    const scanSpy = vi.spyOn(apiClient, 'scanModels').mockResolvedValue(sampleModels);
    const updatePresetSpy = vi.spyOn(apiClient, 'updatePreset').mockResolvedValue({
      ...samplePresets[0],
      name: 'Llama 3.3 Updated',
    });
    const deletePresetSpy = vi.spyOn(apiClient, 'deletePreset').mockResolvedValue(undefined);

    render(<App />);
    await screen.findByText(/NVIDIA RTX 4090/);

    await user.click(screen.getByRole('button', { name: /Models/i }));
    await user.click(screen.getByRole('button', { name: /Scan models/i }));
    expect(scanSpy).toHaveBeenCalledTimes(1);

    await user.click(screen.getByRole('button', { name: /Presets/i }));
    await user.click(screen.getByRole('button', { name: /Edit Llama 3\.3 70B Dual/i }));
    const nameInput = screen.getByLabelText(/Preset name/i);
    await user.clear(nameInput);
    await user.type(nameInput, 'Llama 3.3 Updated');
    await user.click(screen.getByRole('button', { name: /Save changes/i }));
    expect(updatePresetSpy).toHaveBeenCalledTimes(1);

    await user.click(await screen.findByRole('button', { name: /Delete Llama 3\.3 Updated/i }));
    expect(deletePresetSpy).toHaveBeenCalledWith('preset-01');
  });
});
