# CloudPath: diseño del MVP para AWS Cloud Practitioner

- Estado: aprobado para revisión escrita
- Fecha: 2026-07-24
- Nombre: CloudPath, provisional
- Audiencia: público general que prepara AWS Certified Cloud Practitioner
- Enmiendas: 2026-07-24, despliegue en dos repositorios (sección 15)

## 1. Resultado

CloudPath entrevista al estudiante por voz, entiende cómo aprende y genera un
mapa visual de estudio para AWS Cloud Practitioner. Cada evaluación combina
corrección y confianza declarada. El mapa reacciona inmediatamente y luego se
enriquece con un diagnóstico pedagógico cloud sustentado por fuentes oficiales
de AWS.

La demo debe probar en dos minutos que la ruta no es una lista estática: una
respuesta incorrecta con confianza alta inserta una intervención específica
`IAM vs KMS`, explica por qué cambió el recorrido y muestra la fuente utilizada.

## 2. Criterios de éxito

El MVP está completo cuando:

1. Existe un repositorio open source y una URL pública HTTPS.
2. El usuario puede completar una entrevista por voz o su fallback escrito.
3. Se genera un `LearnerProfile` y un mapa de entre 6 y 10 nodos.
4. Una microlección contiene al menos una referencia oficial de AWS.
5. Una evaluación captura respuesta y confianza.
6. La ruta se recalibra visualmente y explica el cambio.
7. El recorrido determinista funciona sin Gemini, Claude ni AWS MCP.
8. El smoke path pasa dos veces y existe una captura o grabación de respaldo.

## 3. Alcance

### Incluido

- Una certificación: AWS Certified Cloud Practitioner.
- Entrevista de máximo seis preguntas.
- Preferencias de video, texto, práctica y explicación oral.
- Mapa inicial de entre 6 y 10 nodos.
- Una microlección demostrable: `IAM vs KMS`.
- Una evaluación con confianza declarada.
- Adaptación visual y explicable.
- Fuentes oficiales mediante AWS Knowledge MCP y catálogo local.
- Persistencia de la sesión en el navegador.
- Modos voz, texto, cacheado y demo determinista.

### Excluido

- Login, pagos y sincronización entre dispositivos.
- Otras certificaciones.
- Jupyter, IDE, sandboxes y recursos AWS reales.
- Cursos completos generados libremente.
- Comunidad, gamificación y analíticas históricas.
- Panel administrativo.

El corte protege entrevista, mapa, evaluación, adaptación, fuentes,
despliegue y fallback. Cualquier característica adicional se elimina antes de
reducir la confiabilidad de ese recorrido.

## 4. Experiencia principal

1. El usuario entra y entiende la propuesta en menos de diez segundos.
2. Concede acceso al micrófono y conversa con el mentor.
3. El mentor captura experiencia, objetivo, tiempo y preferencias.
4. CloudPath muestra el perfil inferido y construye el mapa.
5. El usuario abre la microlección `IAM fundamentals`.
6. Responde `KMS` incorrectamente con confianza alta.
7. El mapa resalta una posible falsa certeza en menos de 300 ms.
8. Claude clasifica la confusión usando el historial reciente.
9. El mapa inserta la microlección correctiva `IAM vs KMS` antes del reintento.
10. La interfaz explica el cambio y muestra una referencia oficial de AWS.

## 5. Arquitectura

La arquitectura seleccionada es `frontend-first-contracts` con una rebanada
full-stack delgada.

```text
Navegador: Vite + React + TypeScript
├── entrevista de voz y texto
├── estado y persistencia local
├── mapa React Flow + Motion
├── evaluación
└── motor adaptativo determinista
              │ HTTPS
              ▼
FastAPI: frontera stateless
├── emisor de tokens efímeros
├── orquestador de Claude
├── gateway AWS Knowledge MCP
├── validación de esquemas
└── health y telemetría técnica
              │
      ┌───────┼────────┐
      ▼       ▼        ▼
Gemini Live  Claude  AWS Knowledge MCP
```

El frontend conserva el estado de aprendizaje y nunca necesita una respuesta
cloud para aplicar una regla básica. FastAPI protege credenciales, normaliza
proveedores y rechaza cualquier salida no válida. No existe base de datos en el
MVP.

### 5.1 Componentes del frontend

`VoiceInterview`
: Administra permisos, captura, reproducción, transcripción y cambio a texto.
  Se conecta directamente con Gemini Live mediante un token efímero.

`SessionStore`
: Mantiene `LearnerProfile`, `RouteState`, `Attempt` y estado de proveedores.
  Persiste una versión reducida en `localStorage`.

`LearningMap`
: Renderiza nodos y aristas, conserva foco y accesibilidad, y aplica
  transiciones de Motion. HyperFrames solo aporta el fondo pre-renderizado.

`Assessment`
: Captura respuesta, confianza y ayudas utilizadas.

`AdaptationEngine`
: Aplica la matriz determinista, crea el cambio provisional, valida parches
  cloud y rechaza respuestas correspondientes a una versión antigua.

`ProviderStatus`
: Traduce latencia o fallo a estados útiles: `Escuchando`, `Analizando`,
  `Actualizando ruta` o `Modo respaldo`.

### 5.2 Componentes del backend

`VoiceTokenService`
: Emite tokens efímeros, cortos y restringidos. Nunca entrega la API key al
  navegador.

`ProfileService`
: Convierte la entrevista en un `LearnerProfile` mediante Claude y valida el
  resultado.

`KnowledgeGateway`
: Consulta el AWS Knowledge MCP remoto mediante Streamable HTTP, normaliza
  referencias y recurre al catálogo local al vencer el límite.

`LessonService`
: Combina perfil, blueprint y referencias para crear la microlección.

`AdaptationService`
: Pide a Claude un diagnóstico pedagógico limitado a operaciones admitidas.
  No muta directamente el mapa.

`ProviderAdapters`
: Aísla los SDK y transportes externos para poder sustituirlos por fixtures
  deterministas en pruebas y demo.

## 6. Contratos HTTP

### `POST /api/voice/token`

Entrega un token efímero con expiración, usos y configuración bloqueada. La
conexión de audio ocurre entre navegador y Gemini para evitar un salto de red
adicional. La emisión de tokens es el primer risk spike por usar una capacidad
experimental.

### `POST /api/profile`

Recibe transcript y respuestas explícitas. Devuelve un `LearnerProfile`
validado. Si Claude falla, construye un perfil determinista desde las respuestas.

### `POST /api/lesson`

Recibe perfil, identificador de tema y referencias normalizadas. Devuelve
contenido, actividad, pregunta y `SourceRef[]`. Si AWS MCP falla, usa el
catálogo local.

### `POST /api/adapt`

Recibe perfil resumido, últimos intentos y `routeVersion`. Devuelve un
`AdaptationDecision`. El frontend aplica la decisión solo si la versión coincide
y todas las operaciones pertenecen a la lista permitida.

### `GET /api/health`

Informa disponibilidad de la aplicación y estado degradado de proveedores sin
exponer secretos.

## 7. Datos

```text
LearnerProfile
  goal, examDate?, weeklyMinutes, experienceLevel
  preferredFormats[], strengths[], gaps[]

RouteState
  routeVersion, nodes[], edges[], activeNodeId

LearningNode
  id, domain, title, format, durationMinutes
  mastery, status, prerequisites[], sourceRefs[]

Attempt
  nodeId, answer, correct, confidence
  responseTimeMs, hintsUsed, createdAt

AdaptationDecision
  requestRouteVersion, diagnosis, rationale
  operations[], sourceRefs[]

SourceRef
  title, url, provider, retrievedAt, cached
```

Las únicas operaciones cloud admitidas son `insert_node`, `reinforce_node`,
`unlock_node`, `reorder_after` y `replace_format`. Los identificadores de nodo
y los límites de duración se validan localmente.

## 8. Adaptación de dos velocidades

### Respuesta inmediata

La combinación entre respuesta y confianza determina la intervención inicial:

| Resultado | Cambio de dominio | Intervención |
| --- | ---: | --- |
| Correcta + confianza alta | +12 | Avanzar |
| Correcta + confianza baja | +8 | Reforzar |
| Incorrecta + confianza alta | -15 | Corregir modelo mental |
| Incorrecta + confianza baja | -8 | Volver al prerrequisito |

Este cambio ocurre localmente en menos de 300 ms y produce una animación
provisional.

### Diagnóstico cloud

Claude recibe perfil, últimos intentos, señales y contexto AWS. Devuelve un
diagnóstico y una propuesta estructurada. En el caso demostrable identifica la
confusión entre control de acceso y cifrado, adapta el formato a las
preferencias y propone `IAM vs KMS` antes del reintento.

El parche válido incrementa `routeVersion`. Un parche tardío con otra versión se
descarta.

## 9. Contenido híbrido

El blueprint y la microlección demostrable viven como datos curados dentro del
repositorio. AWS Knowledge MCP enriquece o actualiza referencias en ejecución.
Claude transforma ese contexto para el perfil del usuario, pero no inventa URLs
ni afirma que su explicación sustituya la guía oficial.

Cada recurso visible indica título, URL, proveedor, fecha de consulta y si se
utilizó caché. La integración remota es de solo lectura, no requiere IAM y no
expone herramientas capaces de modificar recursos AWS.

## 10. Latencia, errores y recuperación

| Proveedor | Umbral de aviso | Límite duro | Recuperación |
| --- | ---: | ---: | --- |
| Gemini Live | 5 s | 10 s | Ofrecer entrevista escrita |
| Claude | 8 s | 16 s | Conservar adaptación determinista |
| AWS Knowledge MCP | 4 s | 8 s | Mostrar catálogo local |

- Después del umbral de aviso la UI permite continuar.
- Cada llamada externa admite como máximo un reintento cuando sea seguro.
- No existe un spinner infinito.
- Una respuesta JSON inválida no modifica el estado.
- Si se pierde la red, la ruta actual permanece navegable.
- Si vuelve un proveedor, la aplicación retorna silenciosamente al modo online.
- Tras recargar, `localStorage` recupera perfil, ruta y progreso.

## 11. Privacidad, seguridad y presupuesto

- El MVP no tiene cuentas, pagos ni datos privados de AWS.
- Se solicita consentimiento de micrófono antes de capturar.
- CloudPath no almacena audio.
- El backend no registra transcripts, prompts ni cuerpos de respuesta.
- Los secretos existen solo en variables del backend.
- Los tokens de voz son efímeros, restringidos y de uso mínimo.
- CORS se limita al origen desplegado y los cuerpos tienen límites de tamaño.
- La telemetría contiene identificador anónimo, proveedor, duración, resultado
  y fallback.
- Una sesión admite máximo seis preguntas, tres llamadas a Claude y dos
  consultas a AWS MCP.
- El presupuesto autorizado es USD 10; gastar o desplegar requiere una
  confirmación separada del usuario.

## 12. Diseño visual

La dirección aprobada es `Mission Control`: canvas azul tinta, violeta para
adaptación, cian para progreso, naranja para intervención y verde para dominio.
La tipografía usa Space Grotesk, Inter y JetBrains Mono.

React Flow y Motion renderizan el mapa funcional. HyperFrames genera solamente
el fondo ambiental y una animación de respaldo; nunca contiene estado de
producto.

El kit canónico se encuentra en `docs/design/cloudpath/`.

## 13. Verificación

### Unitarias

- Las cuatro combinaciones de respuesta y confianza.
- Límites de puntaje y operaciones permitidas.
- Incremento de `routeVersion`.
- Rechazo de parches tardíos o inválidos.
- Límite de llamadas por sesión.
- Serialización y recuperación desde `localStorage`.

### Contratos

- Validación de `LearnerProfile`, `Lesson` y `AdaptationDecision`.
- Fixtures idénticos para frontend y FastAPI.
- Normalización y deduplicación de `SourceRef`.

### Integración

- Perfil real y fallback determinista.
- AWS MCP real y catálogo local.
- Error, timeout, reintento y recuperación de cada adaptador.
- Verificación de que el bundle no contiene secretos.

### E2E

Playwright cubre:

1. Recorrido determinista completo.
2. Gemini no disponible y entrevista escrita.
3. Claude inválido y adaptación local.
4. AWS MCP lento y fuente cacheada.
5. Recarga y recuperación del progreso.

El smoke path se ejecuta mediante `pnpm smoke`. La verificación canónica usa
`pnpm verify -- <comando>`, primero sobre la comprobación más estrecha y después
sobre `pnpm check`.

## 14. Demo de dos minutos

| Tiempo | Acción |
| --- | --- |
| 0:00–0:12 | Explicar el problema |
| 0:12–0:35 | Entrevista de voz y preferencias |
| 0:35–0:52 | Generar el mapa personalizado |
| 0:52–1:10 | Abrir `IAM fundamentals` y su evaluación |
| 1:10–1:30 | Fallar con confianza alta |
| 1:30–1:50 | Insertar la corrección `IAM vs KMS` |
| 1:50–2:00 | Explicar el cambio, mostrar la fuente AWS y cerrar |

Antes de presentar se precalientan backend y caché. Si Gemini no responde a los
cinco segundos se usa texto aunque su límite duro sea diez segundos.

El respaldo incluye perfil, transcript, blueprint, microlección, intento y mapa
precargados, más captura o grabación. El recorrido debe funcionar sin
dependencias externas.

## 15. Despliegue

Enmienda del 2026-07-24: el frontend vive en un repositorio separado y se
despliega en Vercel. La topología de servicio único queda descartada.

Son dos despliegues y dos health checks. Este repositorio contiene la API
FastAPI y los contratos compartidos; el repositorio del frontend consume
`product/contracts/schemas` y se aborda cuando termine el diseño abierto.

Como el frontend ya no comparte origen con la API, CORS vuelve a ser parte del
diseño y no un problema eliminado. El origen permitido es configuración
(`CLOUDPATH_ALLOWED_ORIGINS`), no una constante: el desarrollo local valida el
mismo código contra el servidor de Vite antes de que exista un origen
desplegado. El endpoint que emite el token valida el origen desplegado del
frontend y aplica cuotas globales además de las cuotas de sesión. Esto es
defensa en profundidad para el endpoint: el esquema AuthToken de Gemini no
vincula el token emitido a un origen web.

El proveedor de la API debe aceptar un proceso web de Python y variables de
entorno. La selección y el despliegue requieren aprobación explícita.

## 16. Referencias técnicas

- Google Gen AI SDK: tokens efímeros y Live API:
  <https://ai.google.dev/gemini-api/docs/live-api/ephemeral-tokens>
- Gemini 3.1 Flash Live Preview:
  <https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-live-preview>
- AWS Knowledge MCP Server:
  <https://awslabs.github.io/mcp/servers/aws-knowledge-mcp-server>
- Sistema visual:
  `docs/design/cloudpath/DESIGN.md`
- Prompt maestro:
  `docs/design/cloudpath/OPEN_DESIGN_PROMPT.md`
