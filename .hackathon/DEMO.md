# Demo runbook

Estado al 2026-07-24: **no ensayable todavía.** `pnpm dev` arranca la API pero no
expone ningún endpoint, y `pnpm smoke` no existe. Los datos semilla del recorrido
sí están listos y validados. El guion de abajo es el objetivo, no algo probado.

## One-sentence value

CloudPath convierte una conversación en una ruta de certificación que cambia
cuando descubre cómo aprende y dónde se confunde el estudiante.

## Two-minute path

1. 0:00–0:12 — plantear el problema.
2. 0:12–0:35 — realizar la entrevista de voz.
3. 0:35–0:52 — mostrar el mapa personalizado.
4. 0:52–1:10 — abrir la microlección y la fuente AWS.
5. 1:10–1:30 — fallar una respuesta con confianza alta.
6. 1:30–1:50 — insertar `IAM vs KMS` y explicar el cambio.
7. 1:50–2:00 — cerrar con la propuesta de valor.

## Startup command

`pnpm dev`

## Smoke command

`pnpm smoke`

## Fallback

Modo demo determinista con perfil, transcript, catálogo AWS y mapa precargados.
La entrevista cambia a texto después de cinco segundos sin voz. El recorrido
`IAM vs KMS` no necesita dependencias externas.

- Seed data: listos y validados al arrancar en `product/contracts/fixtures`
  (perfil, transcript de seis preguntas, ruta de 8 nodos sin `IAM vs KMS`,
  lección de intervención con fuente oficial, e intento incorrecto con confianza
  alta) más el catálogo AWS de respaldo en `product/contracts/catalog`.
- Modo determinista: `CLOUDPATH_DEMO_MODE=true` impide toda llamada saliente.
- Local URL: `http://localhost:8000` para el recorrido local.
- Screenshot or recording: se produce al congelar la demo.
- Last known-good commit: se registra al congelar la demo. Nada está commiteado
  todavía; `product/` sigue sin rastrear en git.
