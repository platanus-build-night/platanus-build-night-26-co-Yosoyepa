# Delivery plan

Estado al 2026-07-24: **slice backend determinista integrada; frontend
deliberadamente pausado mientras se refina su diseño.** La aplicación FastAPI
monta sus cinco rutas bajo `/api` y el recorrido profile → lesson → adapt está
probado en la aplicación real. Esto no equivale todavía al producto terminado:
faltan la experiencia visual, el spike de audio en navegador, los
enriquecimientos cloud, `pnpm smoke`, despliegue y ensayo.

## Lo que entregó la preparación

- Layout de dos directorios: `product/api` (FastAPI, gestionado con `uv`) y
  `product/contracts` (la frontera de integración con el repositorio del
  frontend).
- Contratos como fuente única de verdad en `product/api/cloudpath_api/models.py`,
  exportados a 15 JSON Schema en `product/contracts/schemas`. Una prueba falla si
  el esquema publicado se desvía del modelo.
- Datos curados validados al arrancar: blueprint de 25 nodos en los cuatro
  dominios CLF-C02, catálogo de fuentes AWS para 22 nodos, y los fixtures del
  recorrido `IAM vs KMS`.
- Aplicación FastAPI con allowlist de origen, límite del stream real, manejo de
  datos de contrato corruptos, estado y presupuestos aislados por instancia, y
  cinco rutas montadas desde `feature_routers()`.
- Licencia MIT, `.env.example` derivado de la configuración real, y comandos
  `pnpm dev`, `pnpm api:install`, `pnpm api:test`, `pnpm contracts:check`.

## Slice 0: risk spike — PARCIAL

- Hipótesis: confiabilidad y latencia de la entrevista de voz bidireccional en
  vivo dentro del navegador, incluida la recuperación si Gemini Live falla o
  agota cuota.
- Resultado backend: emisión migrada a `POST /v1beta/auth_tokens`,
  `bidiGenerateContentSetup`, `gemini-3.1-flash-live-preview`, modalidad
  `AUDIO` y transcripciones bloqueadas desde el servidor. El mint no
  idempotente se ejecuta una sola vez.
- El diseño mantiene la configuración bloqueada desde el backend, ahora
  mediante `bidiGenerateContentSetup`: modelo, modalidad de audio, instrucciones
  y transcripción no quedan a elección del navegador. La guía más nueva de
  `liveConnectConstraints` queda seguida para una migración posterior, porque
  el servicio real todavía rechazó ese campo con `INVALID_ARGUMENT`.
- Límites implementados: token de vida corta, ventana corta para abrir una
  sesión, `uses=1`, una emisión por sesión y cuota global atómica en memoria.
  El MVP usa una conexión ininterrumpida y pasa a entrevista escrita si cae.
  Una futura reconexión real usará `fieldMask` parcial y solo se incorporará
  después de probar desconexión y reanudación sobre WebSocket.
- Pendiente para cerrar el spike: probar audio bidireccional, transcript,
  permisos de micrófono, recuperación y fallback escrito en un navegador real.
- Kill criterion: 45 minutos para una conversación audible estable y un
  transcript visible. Si falla, la demo principal usa la entrevista escrita y
  la voz queda como bonus, sin comprometer el recorrido.

## Slice backend integrada

| Archivo | Qué es | Evidencia |
| --- | --- | --- |
| `cloudpath_api/adaptation.py` | Motor determinista: matriz, validación de operaciones permitidas, rechazo de parches de versión antigua | 21 pruebas en verde |
| `cloudpath_api/providers/gemini.py` | Adaptador de token efímero Live `v1beta`, uso único y sin retry | Payload exacto y transporte único probados |
| `cloudpath_api/routes/voice.py` | `POST /api/voice/token`, Origin estricto, no-store y degradación escrita | Casos positivos y negativos a través de FastAPI |
| `cloudpath_api/routes/profile.py` | Perfil y ruta deterministas desde respuestas escritas | Respuestas inválidas degradan sin 500 |
| `cloudpath_api/routes/lesson.py` | Microlección `IAM vs KMS` con catálogo AWS curado | Fuente oficial y 404 estable probados |
| `cloudpath_api/routes/adapt.py` | Decisión adaptativa explicable y validada | Camino juzgado y fallos coherentes probados |
| `cloudpath_api/main.py` | Cinco rutas, body cap por chunks, CORS y estado por app | OpenAPI exacto y aislamiento entre apps probados |

## Desarrollo pendiente

1. Enriquecer `/profile` y `/adapt` con Claude detrás del fallback
   determinista ya probado.
2. Enriquecer `/lesson` con AWS Knowledge MCP read-only detrás del catálogo
   local ya probado.
3. Ejecutar el spike real de Gemini Live en navegador; la prueba actual cubre
   emisión y seguridad del token, no audio.
4. `pnpm smoke`: el recorrido juzgado ejecutable de punta a punta. El gate de
   ship lo exige y hoy no existe.
5. Frontend en su propio repositorio, consumiendo `product/contracts/schemas`.

## ORCHESTRATION_PLAN

Estrategia aprobada: `risk-selected-flat`. Máximo dos agentes concurrentes y
sin delegación anidada.

| Fase | Owner | Propiedad exclusiva | Depende de | Criterio de aceptación |
| --- | --- | --- | --- | --- |
| Congelar contratos | Lead | `product/contracts`, modelos compartidos | Ninguna | `pnpm contracts:check` |
| Slice backend | `slice_builder` | `product/api` | Contratos congelados | `pnpm api:test` y rutas montadas en la app real |
| Slice frontend | `slice_builder` | Repositorio `platanus-build-night-26-co-Yosoyepa` | Contratos congelados | build, typecheck y recorrido visual local |
| Integración | Lead | Configuración compartida, smoke y documentación | Backend + frontend | `pnpm smoke` |
| Verificación | `quality_verifier`, solo lectura | Sin propiedad mutable | Integración | `pnpm check`, `pnpm smoke` y evidencia visible |
| Seguridad | Lead, revisión principal | Límites, origen, secretos y logs | Antes de desplegar | casos negativos y ninguna credencial expuesta |

Orden de integración: contratos → backend y frontend en paralelo → integración
del lead → verificación independiente. Si la coordinación supera 15 minutos o
aparece un conflicto de más de cinco minutos, el lead continúa en un solo hilo.

## Cut line

Eliminar otras certificaciones, cuentas, laboratorios, analíticas y
gamificación antes de comprometer el recorrido, despliegue o fallback.

## Decisions

- Arquitectura: `frontend-first-contracts`.
- Persistencia: navegador; backend stateless y sin base de datos.
- Despliegue: dos servicios. La API en este repositorio; el frontend en uno
  aparte sobre Vercel. CORS y la validación de `Origin` del endpoint de emisión
  apuntan al frontend desplegado. El esquema AuthToken no vincula el token
  emitido a ese origen. Enmienda registrada en la sección 15 de la spec.
