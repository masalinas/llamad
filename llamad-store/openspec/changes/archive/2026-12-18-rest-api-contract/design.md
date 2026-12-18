# Design

## Context

See `proposal.md` for motivation and scope.

Este diseño captura la arquitectura y el contrato REST v1 acordados para gestionar un clúster GPU distribuido con `rpc-server` y desplegar modelos LLM mediante `llama-server`, tomando como referencia real de uso:

```bash
./build/bin/llama-server \
  -m /usr/share/ollama/.ollama/models/blobs/sha256-4824460d29f2058aaf6e1118a63a7a197a09bed509f0e7d4e2efb1ee273b447d \
  --rpc ameno.edv.uniovi.es:50052 \
  -ngl 99 \
  -sm layer \
  -ts 0.33,0.67 \
  -c 8192 \
  -fa on \
  -ctk q8_0 -ctv q8_0 \
  --host 0.0.0.0 \
  --port 8081
```

El proyecto se divide en `frontend/` (React), `backend/` (coordinador + agente de nodos GPU) y este store común de OpenSpec (`llamad-store` en `/home/simur/git/llamad/llamad-store`), donde el contrato formal del API REST (por ejemplo, `openapi.yaml`) se guardará en `/home/simur/git/llamad/llamad-store/contracts/`.

## Goals / Non-Goals

**Goals:**
- Establecer un contrato REST v1 (`/api/v1`) y SSE completo e independiente del lenguaje del backend para desacoplar `frontend/` y `backend/`.
- Soportar telemetría real de cada GPU (VRAM total/usada/libre, temperatura, carga) y control remoto de `rpc-server` (`start`, `stop`, `restart`, logs) mediante un agente ligero en cada nodo GPU.
- Mapear los parámetros reales de `llama-server` a payloads JSON estructurados con validación previa y vista previa del comando.
- Resolver manifests de Ollama a nombres legibles además de listar archivos `.gguf`.

**Non-Goals:**
- Implementar autenticación multiusuario o RBAC en v1.
- Sustituir la API de inferencia OpenAI-compatible que ya expone `llama-server` directamente en su puerto (`:8081`).
- Definir todavía el lenguaje/framework concreto del `backend/` (queda registrado como decisión abierta).

## Decisions

### 1. Arquitectura de 3 piezas (Opción B: Frontend + Coordinador + Agente GPU)

```text
+---------------+   REST (/api/v1) + SSE   +---------------------+   REST interno   +-------------------------+
|   frontend/   | <----------------------> |  backend/           | <--------------> |  Agente en nodo GPU     |
|   (React)     |                          |  (Coordinador)      |                  |  (ameno.edv.uniovi.es)  |
+---------------+                          |  - llama-server     |                  |  - nvidia-smi / NVML    |
                                           |  - Ollama / GGUF    |                  |  - gestion rpc-server   |
                                           |  - presets & estado |                  +-------------------------+
                                           +---------------------+
```

- **Motivo**: React no puede lanzar binarios ni leer blobs locales; además `rpc-server` por sí solo no expone telemetría continua de GPU ni permite arrancarse/reiniciarse de forma remota.
- **Alternativa descartada**: Backend solo en el coordinador sin agente en los nodos GPU (solo permitiría healthcheck TCP del puerto `:50052`, sin VRAM/temperatura/carga ni control de `rpc-server`).

### 2. Uso de SSE (`text/event-stream`) para logs y telemetría en vivo

- **Motivo**: El flujo de logs (`llama-server`, `rpc-server`) y telemetría de GPUs es unidireccional (servidor -> navegador). SSE funciona sobre HTTP estándar, reconecta automáticamente y evita la complejidad de mantener WebSockets bidireccionales para comandos que encajan mejor en `POST`.
- **Alternativa considerada**: WebSockets o polling periódico desde React.

### 3. Esquemas JSON principales del contrato `/api/v1`

- **Node (`GET /api/v1/nodes`, `GET /api/v1/nodes/{id}`)**:
  ```json
  {
    "id": "node-ameno",
    "name": "ameno.edv.uniovi.es",
    "host": "ameno.edv.uniovi.es",
    "agentPort": 9090,
    "rpcPort": 50052,
    "isLocal": false,
    "status": "online",
    "rpc": { "status": "running", "pid": 14821, "startedAt": "2026-12-18T18:10:00Z" },
    "gpus": [
      {
        "index": 0,
        "name": "NVIDIA RTX 4090",
        "vramTotalMb": 24576,
        "vramUsedMb": 12400,
        "vramFreeMb": 12176,
        "temperatureC": 58,
        "utilizationPct": 42
      }
    ]
  }
  ```
- **Model (`GET /api/v1/models`)**:
  ```json
  {
    "id": "sha256-4824460d29f2",
    "name": "llama3.3:70b-q4_K_M",
    "source": "ollama",
    "path": "/usr/share/ollama/.ollama/models/blobs/sha256-4824460d29f2058aaf6e1118a63a7a197a09bed509f0e7d4e2efb1ee273b447d",
    "sizeBytes": 42518020096,
    "quantization": "Q4_K_M"
  }
  ```
- **Create Deployment (`POST /api/v1/deployments` y `POST /api/v1/deployments/preview-command`)**:
  ```json
  {
    "name": "llm-cluster-8081",
    "modelPath": "/usr/share/ollama/.ollama/models/blobs/sha256-4824460d29f2058aaf6e1118a63a7a197a09bed509f0e7d4e2efb1ee273b447d",
    "host": "0.0.0.0",
    "port": 8081,
    "splitMode": "layer",
    "gpuLayers": 99,
    "contextSize": 8192,
    "flashAttention": "on",
    "cacheTypeK": "q8_0",
    "cacheTypeV": "q8_0",
    "nodes": [
      { "nodeId": "node-local", "tensorSplit": 0.33 },
      { "nodeId": "node-ameno", "tensorSplit": 0.67 }
    ],
    "extraArgs": []
  }
  ```
- **Error Envelope (`4xx`/`5xx`)**:
  ```json
  {
    "error": {
      "code": "PORT_IN_USE",
      "message": "El puerto 8081 ya esta ocupado por otro despliegue activo.",
      "details": { "port": 8081, "deploymentId": "dep-01" }
    }
  }
  ```

### 4. Estructura de UI React alineada al contrato

- 4 vistas principales: **Nodos GPU**, **Despliegues**, **Modelos**, **Presets**.
- Formulario de despliegue progresivo (Esenciales -> Red y Contexto -> Optimización/Memoria desplegable -> Flags extra) con sliders proporcionales de `tensorSplit` (`-ts`) y vista previa del comando respaldada por `POST /api/v1/deployments/preview-command`.

## Risks / Trade-offs

- **Inyección de argumentos vía `extraArgs` o rutas de modelo** -> El coordinador debe ejecutar `llama-server` con `exec` sin shell (`argv` array, nunca `sh -c`) y validar que `modelPath` pertenece a un directorio permitido.
- **Desincronización entre estado del proceso y estado en memoria tras reinicio del coordinador** -> Persistir metadatos de nodos/presets en disco (SQLite o JSON) y reconciliar procesos/agentes al arrancar.
- **Despliegue del agente en cada nodo GPU del clúster** -> Mantener el agente mínimo y sin dependencias pesadas para facilitar su instalación en nodos como `ameno.edv.uniovi.es`.

## Open Questions

- Stack elegido para `backend/` y el agente GPU (Go como binario único recomendado vs. Node.js/TypeScript vs. Python/FastAPI).
- Detalle del contrato interno entre coordinador y agente GPU (puede cubrirse en un segundo change o al redactar `tasks.md` en `/opsx-propose`).
