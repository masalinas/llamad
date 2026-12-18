# llamad-portal

Portal web en React + TypeScript + Vite + Tailwind CSS para operar un clúster GPU distribuido (`llama-server` + `rpc-server`) sobre el contrato REST/SSE de `llamad-backend` (`/api/v1/*`).

## Requisitos

- Node.js >= 20
- `llamad-backend` ejecutándose en `http://localhost:8080` (o configurado vía `VITE_API_BASE_URL`)

## Instalación

```bash
npm install
```

## Variables de entorno

| Variable | Defecto | Descripción |
| --- | --- | --- |
| `VITE_API_BASE_URL` | *(vacío — usa proxy `/api` en dev o mismo origen en prod)* | URL base del coordinador FastAPI (p. ej. `http://192.168.1.10:8080`) |

## Desarrollo

El servidor de desarrollo de Vite redirige automáticamente `/api/*` a `http://localhost:8080`:

```bash
npm run dev
```

## Tests y Build de producción

```bash
npm test
npm run build
```
