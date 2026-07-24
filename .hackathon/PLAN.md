# Delivery plan

## Slice 0: risk spike

- Hypothesis: Confiabilidad y latencia de la entrevista de voz bidireccional en vivo dentro del navegador, incluida la recuperación si Gemini Live falla o agota cuota.
- Proof: micrófono → token efímero → respuesta audible, con cambio a texto.
- Kill criterion: si no existe una conversación estable al terminar el timebox,
  la demo usa entrevista escrita y la voz queda como intento visible opcional.
- Timebox: 45 minutos

## Slice 1: demo spine

- Input: Perfil y transcript deterministas.
- End-to-end outcome: mapa → microlección → intento incorrecto con confianza
  alta → inserción `IAM vs KMS` → explicación y fuente.
- Verification: pnpm smoke

## Slice 2: cloud enrichment

- Gemini Live para la entrevista.
- Claude para perfil y diagnóstico.
- AWS Knowledge MCP para referencias.
- Cada integración conserva el contrato del fallback.

## Cut line

Eliminar otras certificaciones, cuentas, laboratorios, analíticas y
gamificación antes de comprometer el recorrido, despliegue o fallback.

## Decisions

- Arquitectura: `frontend-first-contracts`.
- Persistencia: navegador; backend stateless y sin base de datos.
