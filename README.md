# CloudPath

<p align="center">
  <img src="./project-logo.png" alt="CloudPath" width="220" />
</p>

**Tu copiloto de voz para construir una ruta personalizada hacia AWS Cloud
Practitioner.**

**Aplicación desplegada:** [cloudpath-front.vercel.app](https://cloudpath-front.vercel.app/)

CloudPath entrevista al estudiante por voz, identifica su disponibilidad,
preferencias y brechas, y genera un mapa visual de aprendizaje. Después de cada
microlección y evaluación, la ruta se recalibra de forma visible y explica por
qué cambió usando fuentes oficiales de AWS.

Proyecto de [Juan Carlos Andrade Unigarro](https://github.com/Yosoyepa) para
**Platanus Build Night 2026 — Bogotá @ Buk**.

## Recorrido de la demo

1. El mentor inicia una entrevista de voz en tiempo real con Gemini Live.
2. CloudPath convierte las respuestas en un perfil y una ruta de 6–10 nodos.
3. El estudiante abre una microlección de fundamentos IAM.
4. Responde incorrectamente una pregunta con confianza alta.
5. La ruta inserta una intervención `IAM vs KMS`, explica la confusión y muestra
   una fuente oficial de AWS.

Si un proveedor externo falla, el mismo recorrido continúa con entrevista por
texto, perfil precargado, catálogo AWS curado y adaptación determinista.

## Requisitos juzgados y evidencia

| Requisito | Implementación y evidencia |
| --- | --- |
| Side project open source desplegado | Licencia [MIT](LICENSE), historial completo y configuración reproducible de Vercel/Railway |
| Demo de dos minutos | Guion, checkpoints y recuperación en [.hackathon/DEMO.md](.hackathon/DEMO.md) |
| Entrevista de voz en tiempo real | Gemini Live con token efímero, consentimiento de micrófono y fallback escrito |
| Ruta personalizada Cloud Practitioner | Mapa React Flow generado desde el perfil y contratos versionados |
| Microlección y evaluación | Flujo IAM, pregunta evaluada e intento persistido en la sesión local |
| Adaptación visible y explicable | Inserción animada `IAM vs KMS`, motivo, operaciones y nueva versión de ruta |
| Fuentes AWS oficiales actuales | Referencias visibles del catálogo AWS y frontera MCP de solo lectura |
| Experiencia visual impactante | Sistema CloudPath, prototipo completo y motion assets en [Web-Prototype](Web-Prototype/) |

El mapa completo requisito → aceptación → estado está en
[.hackathon/RUBRIC.md](.hackathon/RUBRIC.md). El brief original y las decisiones
de alcance están en [.hackathon/BRIEF.md](.hackathon/BRIEF.md) y
[.hackathon/CAPABILITY_PLAN.md](.hackathon/CAPABILITY_PLAN.md).

## Arquitectura

```text
Navegador
  └─ Vite + React + TypeScript + Tailwind + React Flow + Motion
       ├─ estado y fallback determinista local
       └─ HTTPS /api
            └─ FastAPI en Railway
                 ├─ Gemini Live: entrevista por voz
                 ├─ Claude → MiniMax: perfil, ruta y pedagogía
                 ├─ AWS Knowledge MCP: fuentes oficiales read-only
                 └─ contratos y catálogo local: recuperación sin bloqueo
```

- `product/front`: frontend completo desplegado en Vercel, experiencia juzgada
  y estado de sesión.
- `product/api`: límites de seguridad, proveedores y endpoints FastAPI.
- `product/contracts`: esquemas JSON, blueprint, catálogo y fixtures.
- `Web-Prototype`: diseño fuente, logo, pantallas y motion assets.
- `.hackathon`: brief, rúbrica, decisiones, demo y recibos de verificación.

El contenido de `product/front` es el espejo reproducible del
[frontend desplegado](https://github.com/Yosoyepa/cloudpath-front/tree/41c77828c5d068638bb129c1c87f5eb5a1667754)
en el commit `41c7782`.

## Inicio del proyecto

Requiere Node 24+, pnpm 10.13.1, Python 3.12+ y `uv`.

Instala las dependencias del control plane, el frontend y la API:

```bash
corepack enable
pnpm install
pnpm --dir product/front install
pnpm api:install
```

Prepara la configuración local:

```bash
cp .env.example .env
cp product/front/.env.example product/front/.env.local
```

Los valores incluidos permiten ejecutar el recorrido determinista sin
credenciales externas. Para iniciar la API y el frontend juntos:

```bash
pnpm dev
```

- Frontend: `http://localhost:5173`
- API: `http://localhost:8000/api/health`

También se pueden iniciar por separado:

```bash
pnpm dev:api
pnpm dev:web
```

`product/front/.env.local` debe apuntar a la API mediante
`VITE_API_BASE_URL=http://localhost:8000`. Para forzar el recorrido sin llamadas
externas, usa `CLOUDPATH_DEMO_MODE=true` en el `.env` de la raíz. Nunca publiques
ninguno de estos archivos.

## Despliegue

Este repositorio de organización conserva el código y la evidencia para los
jueces. Por la restricción de acceso indicada por Build Night, Vercel y Railway
se conectan al
[repositorio personal espejo](https://github.com/Yosoyepa/agentic-dev-hackathon-setup).

### API — Railway

El `Dockerfile` y `railway.json` de la raíz construyen `product/api`, incluyen
`product/contracts`, escuchan en el `PORT` inyectado por Railway y comprueban
`/api/health`. La opción **Root Directory** debe quedar vacía.

Variables del servicio:

```text
CLOUDPATH_ENVIRONMENT=production
CLOUDPATH_GEMINI_API_KEY=<secret>
CLAUDE_API_KEY=<secret>
MINI_MAX_API_KEY=<secret>
CLOUDPATH_ALLOWED_ORIGINS=["https://<frontend>.vercel.app"]
```

No se debe definir `PORT`; Railway lo inyecta.

### Frontend — Vercel

Configura `product/front` como directorio raíz y:

```text
VITE_API_BASE_URL=https://<api>.up.railway.app
```

Ninguna clave de proveedor puede usar el prefijo `VITE_`.

## Verificación

```bash
pnpm contracts:check
pnpm api:test
pnpm web:test
pnpm web:typecheck
pnpm web:build
pnpm smoke
pnpm check
```

Las ejecuciones aceptadas quedan ligadas al fingerprint del repositorio mediante
`pnpm verify -- <comando>` y se registran en `.hackathon/state.json`.

## Seguridad y límites del MVP

- Sin login, pagos ni almacenamiento de audio.
- Secretos exclusivamente en el backend.
- CORS limitado al origen configurado.
- Tokens de voz efímeros, de un solo uso y con cuotas de demo.
- Timeouts, un reintento seguro y degradación determinista.
- AWS Knowledge MCP en modo read-only.
- Presupuesto externo limitado a USD 10.

## Licencia

[MIT](LICENSE)
