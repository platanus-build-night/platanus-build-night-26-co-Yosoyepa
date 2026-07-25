# CloudPath: diseño del frontend

- Estado: aprobado por el usuario; pendiente de revisión escrita
- Fecha: 2026-07-24
- Alcance: frontend web del MVP para AWS Cloud Practitioner
- Dirección aprobada: `Route Ignition`, impacto desde el primer viewport
- Fuente visual: `Web-Prototype/`, tratado como referencia inmutable

## 1. Resultado y criterio de diseño

El frontend debe demostrar en menos de diez segundos que CloudPath no entrega
una lista de enlaces: construye una trayectoria de aprendizaje que escucha,
evalúa evidencia y cambia de forma visible cuando detecta una brecha.

La firma de producto es el mapa adaptativo. El orbe de voz, el fondo ambiental
y los efectos de puntos son señales de estado secundarias; nunca reemplazan el
mapa ni bloquean el recorrido.

La demo juzgada debe completar en dos minutos:

```text
landing con Route Ignition
→ entrevista de voz o texto
→ perfil y mapa inicial
→ IAM fundamentals
→ respuesta KMS incorrecta + confianza alta
→ adaptación local inmediata
→ insertar IAM vs KMS
→ explicar el cambio y mostrar una fuente oficial de AWS
```

## 2. Alcance

### Incluido

- Aplicación Vite, React, TypeScript y Tailwind dentro de `product/web/`.
- Landing con una demostración animada del mapa desde el primer viewport.
- Entrevista con consentimiento de micrófono, Gemini Live y fallback escrito.
- Mapa funcional de 6 a 10 nodos con React Flow.
- Microlección inicial de fundamentos de IAM.
- Evaluación con respuesta y confianza obligatoria.
- Recalibración explicable que inserta `IAM vs KMS`.
- Fuente oficial de AWS y estado de caché visible.
- Persistencia reducida de la sesión en el navegador.
- Modo determinista que no depende de Gemini, Claude ni AWS MCP.
- Responsive, teclado, reducción de movimiento y estados de error.

### Excluido

- Login, pagos, otras certificaciones y sincronización entre dispositivos.
- Laboratorios cloud, Jupyter, IDE remoto o recursos reales de AWS.
- Gamificación, comunidad, analíticas históricas y panel administrativo.
- Generación libre de cursos completos.
- Secuencias grandes de imágenes como dependencia del hero.
- Launcher, controles de simulación y etiquetas de hackathon en la experiencia
  pública.

## 3. Disposición del prototipo

`Web-Prototype/` conserva su papel de artefacto de diseño. No se convierte en la
aplicación, no se modifica durante la construcción y no se importa mediante
rutas relativas desde producción.

Se conservan:

- la paleta semántica y el contraste por luminosidad;
- el símbolo de trayectoria y nodos;
- Space Grotesk, Inter y JetBrains Mono;
- Lucide con trazo aproximado de `1.75px`;
- el tono de la copia, las fuentes AWS y la explicación antes/después;
- captions, fallback escrito, respuesta más confianza y estados de proveedor.

Se reemplazan:

- el hero genérico centrado por una prueba inmediata del producto;
- la lista vertical que imita un mapa por un grafo real;
- las superficies uniformemente brillantes por pantallas de producto más mates;
- la adaptación redundante por la secuencia coherente de la sección 7;
- el permiso implícito del micrófono por consentimiento explícito;
- los controles de QA visibles por fixtures activados fuera del camino juzgado.

Se eliminan de producción:

- el launcher de pantallas;
- textos como `prototype` o `hackathon`;
- partículas y video de fondo permanentes en las pantallas funcionales;
- secciones genéricas de características cuando una demostración real las
  sustituye.

## 4. Arquitectura de información

| Ruta | Propósito |
| --- | --- |
| `/` | Propuesta, Route Ignition y CTA |
| `/interview` | Consentimiento, voz, captions, fallback y señales |
| `/route` | Mapa funcional inicial o vigente |
| `/lesson/:nodeId` | Microlección, actividad y fuentes |
| `/assessment/:nodeId` | Respuesta, confianza y feedback inmediato |
| `/route/recalibrated` | Cambio antes/después, explicación y próximo paso |

`Fuentes` enlaza a la sección `#sources` de la lección activa. No existe una
pantalla independiente de fuentes en el MVP.

El CTA está visible en el primer viewport y permite entrar a la entrevista sin
completar la coreografía de scroll.

## 5. Sistema visual

### Color

| Rol | Valor |
| --- | --- |
| Canvas | `#070B18` |
| Superficie | `#0F172A` |
| Elevada | `#111C33` |
| Borde | `#25324A` |
| Texto | `#F8FAFC` |
| Texto secundario | `#94A3B8` |
| Progreso y voz | `#22D3EE` |
| Adaptación | `#8B5CF6` |
| Brecha | `#FB923C` |
| Dominio | `#34D399` |

El color siempre se acompaña de texto, icono, forma o patrón. Naranja significa
brecha; violeta, intervención; verde, dominio. Estos significados no cambian
entre landing, mapa y evaluación.

### Tipografía

- Space Grotesk: títulos y cifras de impacto.
- Inter: navegación, cuerpo, botones y formularios.
- JetBrains Mono: señales, estados, versiones y metadatos.

Las fuentes se alojan localmente y se subsetean. Ningún texto funcional baja de
`12px`; metadatos relevantes usan al menos `12px` en móvil.

### Superficies e iconos

Las pantallas de producto usan superficies mates, bordes finos y resplandor
solo para estados activos. El landing admite mayor profundidad. Lucide es la
única familia de iconos; no se usan emojis ni ilustraciones espaciales de stock.

## 6. Route Ignition

La landing usa una sola escena sticky de aproximadamente `240vh`. El contenido
textual permanece estable y la animación responde al progreso del scroll sin
alterar la velocidad nativa:

| Progreso | Estado |
| ---: | --- |
| `0–18%` | Un pulso cyan enciende la trayectoria parcial |
| `18–42%` | Aparecen señales de entrevista y nodos iniciales |
| `42–62%` | La ruta se completa y muestra prerrequisitos |
| `62–78%` | Una brecha naranja interrumpe una arista |
| `78–94%` | Se inserta un nodo violeta y los vecinos se reacomodan |
| `94–100%` | La trayectoria se estabiliza y termina en verde |

La escena se implementa con SVG y Motion, no con React Flow, para mantener
pequeño el bundle inicial. Usa datos deterministas equivalentes al flujo real.
React Flow se carga de forma diferida al entrar en `/route`.

Reglas:

- cámara fija y texto inmóvil;
- únicamente trayectoria, nodos, evidencia y halos se animan;
- sin parallax en bloques de lectura ni scroll-jacking;
- no más de una sección sticky;
- la recalibración funcional dura como máximo `900ms`;
- `prefers-reduced-motion` muestra una secuencia de estados discretos o el
  estado final;
- móvil y `save-data` reciben una composición estática simplificada;
- el hero conserva CTA, foco y semántica aunque falle Motion.

Los puntos inspirados en Flicker se reservan para `escuchando`, `pensando` y
`recalculando`. Se implementan como SVG o elementos locales; adoptar una
dependencia externa exige verificar licencia, estabilidad y peso.

## 7. Narrativa IAM/KMS corregida

El mapa inicial contiene `security-iam-fundamentals` como nodo activo. La
primera microlección explica identidad, autenticación, autorización, usuarios,
roles y políticas sin enseñar todavía el contraste correctivo completo.

La evaluación pregunta qué servicio resuelve un problema de acceso. El usuario
del demo elige KMS incorrectamente y declara confianza alta. La regla local
aplica `-15`, marca una posible falsa certeza y crea una intervención
provisional en menos de `300ms`.

El parche válido inserta `security-iam-vs-kms`, incrementa `routeVersion` y
reorganiza el mapa. La microlección correctiva contrasta acceso con cifrado,
incluye la fuente AWS y conduce a un reintento.

La API existente necesita contenido y routing para
`security-iam-fundamentals`; el esquema de contratos no cambia. La integración
no puede comenzar con datos reales hasta que este contenido exista.

## 8. Componentes y fronteras

```text
product/web/
├── public/
│   ├── brand/
│   └── media/
├── src/
│   ├── app/                 router, providers y shell
│   ├── pages/               una página por ruta pública
│   ├── features/
│   │   ├── landing/         Route Ignition
│   │   ├── interview/       voz, transcript y señales
│   │   ├── route/           React Flow y adaptación
│   │   ├── lesson/          contenido y fuentes
│   │   └── assessment/      respuesta y confianza
│   ├── state/               sesión, reducer y persistencia
│   ├── contracts/generated/ snapshot transportable
│   ├── api/                 cliente, timeouts y errores
│   ├── components/          navegación, feedback y fuentes
│   ├── content/             copia curada
│   └── styles/              tokens, base y React Flow
└── tests/                   unitarias y E2E
```

Todo lo requerido por el frontend vive bajo `product/web/` para poder migrarlo
después a su repositorio de Vercel. No importa módulos ubicados fuera de esa
carpeta.

`SessionProvider`
: Posee perfil, ruta, intentos, versión y estado degradado. Expone comandos, no
  mutaciones directas.

`VoiceInterview`
: Solicita consentimiento, obtiene el token efímero, conecta Gemini Live,
  presenta captions y conmuta a texto.

`LearningMap`
: Recibe `RouteState` controlado. Los tipos de nodo y arista se declaran fuera
  del componente. Los nodos no son arrastrables, pero sí enfocables.

`AdaptationEngine`
: Aplica la matriz local, conserva la versión de solicitud y valida operaciones
  cloud antes de modificar el estado.

`SourceCard`
: Muestra título, proveedor, URL, fecha de consulta y uso de caché.

## 9. Datos, voz y persistencia

El flujo feliz es:

```text
consentimiento
→ GET/POST token efímero
→ navegador ↔ Gemini Live
→ transcript visible
→ POST /api/profile
→ perfil + ruta v1
→ evaluación local
→ POST /api/adapt con requestRouteVersion
→ validar operaciones
→ ruta v2
```

Gemini, Claude y AWS MCP enriquecen la experiencia, pero ninguno bloquea el
camino determinista. La UI ofrece continuar a los `5s`, `8s` y `4s`; abandona
la espera a los `10s`, `16s` y `8s`, respectivamente.

No se almacenan audio, tokens, secretos ni transcript completo. `localStorage`
contiene únicamente perfil reducido, ruta, intentos y versión de esquema. Un
identificador anónimo puede vivir en `sessionStorage`.

Los contratos se generan dentro de `src/contracts/generated/` con hash y commit
de origen. `web:contracts:check` detecta divergencia. Tras migrar el frontend,
el snapshot permanece versionado y se sincroniza desde un commit fijo de la API.

La única variable pública de despliegue es `VITE_API_BASE_URL`.

## 10. Errores y recuperación

- Micrófono rechazado: explicar el estado y abrir el formulario escrito.
- Gemini lento o sin cuota: conservar respuestas y continuar por texto.
- Claude inválido: generar perfil o adaptación determinista.
- AWS MCP lento: mostrar el catálogo local y marcar la fuente como cacheada.
- Red perdida: mantener la ruta navegable y permitir reintento explícito.
- Parches atrasados: descartar si `requestRouteVersion` no coincide.
- Estado local incompatible: migrar si existe una versión admitida; en otro
  caso conservar una copia de recuperación y reiniciar con explicación.
- Animación fallida: mostrar el estado final sin bloquear CTA ni navegación.
- Validación: mensaje inline, foco en el primer error y conservación de datos.
- No existen spinners infinitos ni más de un reintento seguro por proveedor.

## 11. Accesibilidad y responsive

- Consentimiento antes de activar el micrófono.
- Captions persistentes y modo escrito equivalente.
- Evaluación implementada con grupo de radios y confianza obligatoria.
- Foco visible, orden lógico y anuncios `aria-live` para recalibración.
- Después de insertar un nodo, el foco pasa a un resumen del cambio, no al nodo
  en movimiento.
- El mapa dispone de una vista textual equivalente.
- En móvil, la inserción se muestra inmediatamente; no queda escondida detrás
  de una pestaña.
- Áreas táctiles mínimas de `44×44px`.
- Contraste WCAG AA y ausencia de información dependiente solo del color.
- `prefers-reduced-motion` evita scrub y desplazamientos de layout.

## 12. Rendimiento y assets

- React Flow y páginas pesadas se cargan con `React.lazy`.
- Motion usa `LazyMotion`.
- No se añade Dagre: el layout de 6 a 10 nodos es determinista por
  prerrequisitos.
- React Flow conserva posiciones; Motion no anima el transform exterior que
  controla el canvas.
- Solo se decodifica el clip activo del orbe.
- El fondo actual puede usarse únicamente en landing, de forma diferida, con
  poster y pausa fuera de viewport.
- Ningún video aparece de forma permanente en las pantallas de producto.
- Las fuentes son locales y los SVG no dependen de texto embebido para el
  wordmark.

Presupuestos iniciales, ajustables solo con evidencia:

| Recurso | Presupuesto comprimido |
| --- | ---: |
| JS inicial de landing | `≤ 180KB` |
| Chunk diferido de mapa | `≤ 220KB` |
| CSS total | `≤ 60KB` |
| Medios iniciales | `≤ 1.5MB` |
| Total de medios del frontend | `≤ 3MB` |

La secuencia de imágenes queda fuera del MVP. Si una prueba posterior demuestra
que aporta más que SVG/Motion, será una mejora desktop diferida con poster
móvil, máximo 36–48 frames y sin contener estado crítico.

## 13. Prompt para un recurso ambiental opcional

```text
Create a restrained cinematic background animation for an adaptive AI learning
platform called CloudPath.

FORMAT
16:9, 1920x1080, 8 seconds, 24 fps, seamless loop, locked camera.
Keep the left 42% dark and visually quiet for readable UI text.
Concentrate visual activity in the center-right area.

VISUAL STORY
Begin in a deep midnight mission-control environment (#070B18).
A single cyan signal pulse (#22D3EE) appears on the right.
The pulse expands into a sparse dot matrix and a delicate curved trajectory.
Small violet signals (#8B5CF6) briefly join the trajectory.
One restrained orange pulse (#FB923C) represents a detected knowledge gap.
The signals reorganize smoothly and settle into a calm green state (#34D399).

STYLE
Premium data visualization, precise, intelligent and understated.
Dark matte surfaces, subtle depth, controlled volumetric glow and crisp
particles. The motion must feel like evidence being processed, not outer space.
Use stable geometry and consistent lighting across every frame.

AVOID
No text, logos, dashboards, people, planets, galaxies, star fields, neon
tunnels, camera movement, rapid flashes, excessive particles, sci-fi HUD
clichés, lens flares, liquid blobs, motion blur, flicker or unstable geometry.

DELIVERABLES
- H.264 MP4 optimized for web, under 1.5 MB if possible
- static AVIF/WebP poster
- transparent-background orb variant if supported
- matching first and last frames
```

Este recurso es opcional. Route Ignition conserva toda la narrativa aunque el
archivo no exista o no cargue.

## 14. Verificación

### Unitarias

- matriz de respuesta y confianza;
- layout determinista del mapa;
- inserción, versión y descarte de parches tardíos;
- reducer, persistencia y migración local;
- estados de entrevista y fallback;
- reducción de movimiento.

### Contratos e integración

- snapshot de esquemas vigente;
- errores, timeout y recuperación de cada proveedor;
- fuente AWS normalizada y catálogo local;
- bundle y `dist/` sin secretos;
- recarga y restauración de sesión.

### E2E y visual

Playwright recorre dos veces:

```text
landing
→ entrevista escrita determinista
→ perfil y mapa de 8 nodos
→ IAM fundamentals
→ KMS incorrecto + confianza alta
→ inserción IAM vs KMS
→ explicación
→ fuente AWS
```

También cubre permiso de micrófono rechazado, proveedor degradado, parche con
versión antigua, teclado, `prefers-reduced-motion` y restauración.

Se capturan al menos `390×844` y `1440×900`. La prueba visual verifica que la
adaptación sea perceptible en móvil y que no exista overflow horizontal.

Comandos previstos:

```text
pnpm web:contracts:check
pnpm web:typecheck
pnpm web:test
pnpm web:build
pnpm web:e2e
pnpm web:visual
pnpm smoke
```

Cada comprobación aceptada se registra mediante `pnpm verify -- <comando>`.

## 15. Orquestación de implementación

El lead posee scaffold, router, contratos, estado compartido, cliente API,
integración y decisión final. Se usan como máximo dos colaboradores simultáneos
y ninguna pareja modifica el mismo archivo.

La implementación se divide por slices, no por propiedades transversales como
“fuentes” o “transiciones”, porque estas últimas provocarían conflictos:

1. Slice experiencia: landing, Route Ignition, shell y entrevista.
2. Slice producto: React Flow, lección, evaluación y recalibración.
3. Integración del lead: contratos, estado, API, copy coherente y smoke.
4. Revisión read-only: suavizado, responsive, tipografía, movimiento reducido,
   iconografía y presupuesto.

Se utilizarán dos sesiones de Kimi con propiedad exclusiva y criterios de
aceptación definidos en el plan. Los subagentes de Codex harán descubrimiento,
verificación y slices sin solaparse. MiniMax se reserva para trabajo de bajo
impacto: inventario de assets, normalización de copy, detección de errores de
formato y resumen de salidas de prueba. Ninguna conclusión de estos agentes se
acepta sin inspección del diff y verificación fresca por el lead.

## 16. Corte y definición de terminado

Si el tiempo obliga a cortar, se eliminan primero el fondo ambiental, la voz
real, transiciones secundarias y luego cualquier contenido fuera del demo. No
se corta el mapa funcional, la evaluación con confianza, la recalibración
visible, la fuente AWS, el fallback ni el despliegue.

El frontend está terminado cuando:

- todos los must-haves tienen evidencia;
- los comandos canónicos pasan con recibos frescos;
- el smoke completo funciona dos veces;
- la ruta móvil y la de reducción de movimiento funcionan;
- existe fallback local y captura o grabación;
- el repositorio frontend puede extraerse sin imports externos;
- `pnpm status` informa `demo`.

