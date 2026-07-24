# Challenge brief

## Problem and user outcome

Aspirantes a AWS Cloud Practitioner no saben por dónde empezar ni cómo adaptar el estudio a su tiempo, formato preferido y brechas reales; CloudPath los entrevista por voz y genera una ruta visual que se recalibra con su desempeño.

## Judged must-haves

Side project open source desplegado; demo de 2 minutos; entrevista de voz en tiempo real; ruta visual personalizada para Cloud Practitioner; una microlección y evaluación; adaptación visible y explicable; fuentes oficiales AWS actuales; experiencia visual impactante.

## Constraints

Vite + React + TypeScript + Tailwind + React Flow + Motion; FastAPI; Claude API para perfil y pedagogía; Gemini Live para voz; AWS Knowledge MCP read-only; presupuesto máximo autorizado USD 10; licencia open source; plazo 1:15 a. m.

## Security, privacy, and access

Sin login ni pagos en el MVP; no guardar audio ni información sensible; perfil de estudio con identificador local; secretos solo en backend; endpoints MCP read-only; consentimiento explícito para micrófono; no exponer claves al navegador.

## Scale and reliability

Optimizado para demo y decenas de usuarios, no escala masiva; actualización
local del grafo menor a 300 ms; aviso de demora a los 5/8/4 segundos y límite
duro a los 10/16/8 segundos para Gemini, Claude y AWS MCP respectivamente; un
reintento seguro y degradación sin bloquear el recorrido.

## Riskiest unknown

Confiabilidad y latencia de la entrevista de voz bidireccional en vivo dentro del navegador, incluida la recuperación si Gemini Live falla o agota cuota.

## Demo spine

Hablar con el mentor, capturar una preferencia y una brecha, generar el mapa de aprendizaje, responder una pregunta con confianza alta pero incorrectamente y ver cómo la ruta inserta una corrección IAM vs KMS con explicación y fuente AWS.

## Runtime and fallback

- Start command: pnpm dev
- Smoke command: pnpm smoke
- Offline/demo fallback: Modo demo determinista con perfil y transcript precargados, catálogo AWS curado y mapa local; entrevista por texto si no hay voz; animación HyperFrames y captura de respaldo; recorrido IAM vs KMS ejecutable sin dependencias externas.

## Selected approach

- Archetype: web
- Workflow: lean
- MCP profiles: AWS Knowledge MCP y Playwright
- Cut line: eliminar otras certificaciones, cuentas, laboratorios, analíticas y
  gamificación antes de comprometer el recorrido, despliegue o fallback.
