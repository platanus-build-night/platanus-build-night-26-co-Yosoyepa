# CloudPath

CloudPath entrevista por voz a quien prepara la certificación AWS Certified
Cloud Practitioner, entiende cómo aprende y genera un mapa visual de estudio.
Cada evaluación combina corrección y confianza declarada, así que la ruta se
recalibra en vivo y explica el cambio con fuentes oficiales de AWS.

El diseño aprobado está en
[`../docs/superpowers/specs/2026-07-24-cloudpath-design.md`](../docs/superpowers/specs/2026-07-24-cloudpath-design.md).

## Dos repositorios

El producto se reparte en dos repositorios:

- **Este repositorio** contiene la API (`api/`) y los contratos compartidos
  (`contracts/`).
- **El frontend vive en un repositorio aparte** y despliega en Vercel. No se
  construye aquí y no existe ningún directorio de frontend en este árbol.

Por eso `contracts/` es la frontera de integración: `api/cloudpath_api/models.py`
es la única fuente de verdad y exporta JSON Schema a `contracts/schemas/`, que el
repositorio del frontend consume. Cualquier cambio de forma se negocia ahí, no
por acuerdo verbal. Un test falla cuando los esquemas versionados se desvían.

## Estructura

```
product/
  api/        Servicio FastAPI sin estado (uv, Python >= 3.12)
  contracts/  JSON Schema, fixtures y catálogo local compartidos
```

Detalle de endpoints, contratos y garantías de seguridad del backend en
[`api/README.md`](api/README.md).

## Puesta en marcha desde un checkout limpio

Requiere Node >= 20 con pnpm y [uv](https://docs.astral.sh/uv/). Desde la raíz
del repositorio:

```bash
pnpm api:install       # uv sync --extra dev en product/api
pnpm dev               # uvicorn con reload en http://localhost:8000
pnpm api:test          # uv run pytest
pnpm contracts:check   # verifica que los esquemas versionados no se desviaron
```

`GET /api/health` responde siempre y reporta el estado por proveedor, sin
revelar credenciales.

## Variables de entorno

Se copian de [`../.env.example`](../.env.example) a un `.env` local. Todas llevan
el prefijo `CLOUDPATH_` y las lee `api/cloudpath_api/config.py`:

| Variable | Para qué sirve |
| --- | --- |
| `CLOUDPATH_ENVIRONMENT` | `local` o `production` |
| `CLOUDPATH_ALLOWED_ORIGINS` | Origen permitido por CORS (el frontend despliega aparte) |
| `CLOUDPATH_DEMO_MODE` | Fuerza el recorrido determinista, sin proveedores |
| `CLOUDPATH_MAX_BODY_BYTES` | Límite de tamaño del cuerpo de petición |
| `CLOUDPATH_ANTHROPIC_API_KEY` / `CLOUDPATH_ANTHROPIC_MODEL` | Diagnóstico pedagógico con Claude |
| `CLOUDPATH_GEMINI_API_KEY` / `CLOUDPATH_GEMINI_LIVE_MODEL` | Tokens efímeros para la entrevista por voz |
| `CLOUDPATH_AWS_KNOWLEDGE_MCP_URL` | AWS Knowledge MCP Server para fuentes oficiales |

Sin credenciales la aplicación no se rompe: degrada al camino determinista.
La voz cae a entrevista escrita, la adaptación usa la matriz determinista y la
microlección usa el catálogo local curado. Los secretos existen solo en
variables del backend, nunca se exponen al navegador y nunca se commitean.

## Licencia

MIT. Ver [`../LICENSE`](../LICENSE).

## Aprobación humana

El presupuesto autorizado es USD 10. Desplegar, seleccionar proveedor de hosting
o gastar dinero requiere una confirmación humana explícita y separada; ningún
agente lo hace por su cuenta.
