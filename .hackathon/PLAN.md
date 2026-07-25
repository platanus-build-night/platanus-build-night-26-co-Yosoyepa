# Delivery plan

Estado al 2026-07-24: **preparación terminada y desarrollo parcial no
integrado.** Se conserva el núcleo útil escrito accidentalmente —contratos,
datos, motor adaptativo, adaptadores y pruebas—, pero no se cuenta como slice
terminada porque la aplicación principal todavía no monta las rutas ni existe
un recorrido visible de extremo a extremo.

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
- Esqueleto de aplicación que arranca sin rutas: allowlist de origen, límite de
  tamaño de cuerpo, manejo de datos de contrato corruptos, y un único punto de
  extensión `feature_routers()` en `main.py`.
- Licencia MIT, `.env.example` derivado de la configuración real, y comandos
  `pnpm dev`, `pnpm api:install`, `pnpm api:test`, `pnpm contracts:check`.

## Slice 0: risk spike — PENDIENTE

- Hipótesis: confiabilidad y latencia de la entrevista de voz bidireccional en
  vivo dentro del navegador, incluida la recuperación si Gemini Live falla o
  agota cuota.
- Resultado parcial: el agente anterior contrastó el método legado
  `POST v1alpha/auth_tokens` y el campo de respuesta `name` con el discovery
  oficial. La guía oficial actualizada el 2026-07-23 muestra
  `liveConnectConstraints` y conecta el token con Live API `v1beta`; por tanto
  el payload existente con `bidiGenerateContentSetup` no se considera vigente
  hasta migrarlo y probarlo contra el servicio actual.
- El diseño mantiene la configuración bloqueada desde el backend, ahora
  mediante `liveConnectConstraints`: modelo, modalidad de audio, instrucciones
  y transcripción no quedan a elección del navegador.
- Límites que deben conservarse: token de vida corta, ventana corta para abrir
  una sesión y máximo dos usos para permitir una reconexión.
- El modelo configurado, `gemini-live-2.5-flash-preview`, fue retirado. Antes de
  considerar resuelto el spike hay que migrarlo a
  `gemini-3.1-flash-live-preview` y probar audio bidireccional, transcript,
  permisos de micrófono y fallback escrito en un navegador real.
- Kill criterion: 45 minutos para una conversación audible estable y un
  transcript visible. Si falla, la demo principal usa la entrevista escrita y
  la voz queda como bonus, sin comprometer el recorrido.

## Implementación adelantada que ya existe en el repositorio

Se escribió durante la preparación, excede su alcance, y se conserva por decisión
explícita del responsable. **No está montada**: `feature_routers()` devuelve
vacío, así que la API no expone ningún endpoint todavía. Quien desarrolle decide
si la adopta o la reemplaza.

| Archivo | Qué es | Evidencia |
| --- | --- | --- |
| `cloudpath_api/adaptation.py` | Motor determinista: matriz, validación de operaciones permitidas, rechazo de parches de versión antigua | 21 pruebas en verde |
| `cloudpath_api/providers/gemini.py` | Adaptador de token efímero legado | Estructura interna probada, pero requiere migración a `liveConnectConstraints` y Live `v1beta` |
| `cloudpath_api/routes/voice.py` | `POST /voice/token`, degrada a texto sin 5xx | 7 pruebas en verde, **sin montar** |
| `cloudpath_api/providers/base.py` | Llamadas acotadas con límite duro y un reintento seguro | Cubierto por las pruebas de voz |
| `cloudpath_api/session.py`, `deps.py` | Presupuesto por sesión (6 preguntas, 3 Claude, 2 MCP) y cableado | Cubierto por pruebas unitarias, pero el token de voz consume hoy el contador equivocado |

## Correcciones obligatorias antes de montar endpoints

1. Migrar la emisión a `liveConnectConstraints`, Live API `v1beta` y
   `gemini-3.1-flash-live-preview`; después ejecutar el spike en navegador.
2. Crear un presupuesto independiente de sesión de voz: un token por
   entrevista, con como máximo dos usos para reconexión. Las seis preguntas se
   controlan dentro de la entrevista, no minteando seis tokens.
3. Añadir una cuota global de proceso/proveedor. Un `x-cloudpath-session`
   elegido por el navegador no evita que un cliente rote identificadores.
4. Validar `Origin` en el endpoint de emisión, devolver
   `Cache-Control: no-store` y documentar que CORS no vincula el token emitido
   a un origen.
5. Aplicar el límite de cuerpo sobre el stream real; `Content-Length` por sí
   solo no detiene cuerpos enviados con transferencia fragmentada.
6. Montar las rutas en la aplicación principal y probarlas a través de esa
   aplicación, no únicamente mediante routers aislados.
7. Congelar y versionar los JSON Schema que consumirá el segundo repositorio;
   una copia manual sin comprobación no constituye una frontera de contratos.

## Desarrollo pendiente

1. Montar o reemplazar `/voice/token` en `feature_routers()`.
2. `POST /profile`: transcript y respuestas a `LearnerProfile` + `RouteState`
   desde el blueprint, con fallback determinista si Claude falla.
3. `POST /lesson`: microlección con `SourceRef[]` oficiales vía AWS Knowledge MCP
   read-only, con fallback al catálogo curado.
4. `POST /adapt`: diagnóstico pedagógico de Claude validado contra las cinco
   operaciones permitidas antes de tocar el mapa.
5. `GET /health`: disponibilidad y estado por proveedor, sin llamadas salientes.
6. `pnpm smoke`: el recorrido juzgado ejecutable de punta a punta. El gate de
   ship lo exige y hoy no existe.
7. Frontend en su propio repositorio, consumiendo `product/contracts/schemas`.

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
