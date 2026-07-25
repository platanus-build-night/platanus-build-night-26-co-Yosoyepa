# Rubric evidence map

La slice backend determinista está integrada, pero ningún requisito visual o de
despliegue se declara completo. La columna de estado separa la evidencia API
real del recorrido visible que todavía falta.

| Requirement | Must/bonus | Acceptance evidence | Insumo verificado hoy | Owner | Status |
| --- | --- | --- | --- | --- | --- |
| Repositorio open source y URL pública | Must | README, licencia y smoke sobre HTTPS | LICENSE MIT y READMEs presentes; `pnpm check:setup` PASS | Lead | Parcial: falta URL pública |
| Entrevista de voz en tiempo real | Must | Conversación audible y transcript; fallback escrito | `/api/voice/token` usa Live `v1beta`, modelo vigente, `uses=1`, setup restringido, Origin y cuotas; la sesión MVP es ininterrumpida y falta probar audio/transcript/fallback en navegador | Lead | Parcial: backend listo, spike visible pendiente |
| Perfil personalizado | Must | Perfil visible derivado de las respuestas | `/api/profile` transforma respuestas escritas válidas o inválidas en perfil + ruta deterministas | Lead | Parcial: endpoint listo, UI/Claude pendientes |
| Ruta visual Cloud Practitioner | Must | Mapa React Flow de 6–10 nodos | Blueprint de 25 nodos con prerrequisitos cerrados; ruta demo de 8 nodos validada | Lead | Pendiente: sin UI |
| Microlección y evaluación | Must | Recorrido `IAM vs KMS` y un intento registrado | `/api/lesson` sirve la lección y evaluación curadas; el camino API completo registra el intento fixture | Lead | Parcial: endpoint listo, UI pendiente |
| Adaptación explicable | Must | Inserción animada, motivo y `routeVersion` nuevo | `/api/adapt` devuelve diagnóstico, motivo y operaciones validadas; fallos incoherentes producen 422 estable | Lead | Parcial: endpoint listo, animación pendiente |
| Fuente AWS oficial | Must | `SourceRef` visible con URL y fecha | `/api/lesson` y `/api/adapt` devuelven referencias `amazon.com` curadas | Lead | Parcial: API lista, evidencia visible/MCP pendientes |
| Demo reproducible en dos minutos | Must | Ensayo cronometrado y grabación de respaldo | Ninguno | Lead | Pendiente |

## Evidencia de la preparación

Comandos ejecutados con evidencia fresca después de corregir los artefactos:

- `pnpm verify -- pnpm check` → mirrors y setup PASS; 25 pruebas del harness.
- `pnpm verify -- pnpm api:test` → recibo canónico de las 69 pruebas del backend
  sobre el fingerprint final.
- `pnpm verify -- pnpm contracts:check` → 15 esquemas sincronizados.
- `pnpm hackathon gate scope` → PASS con la decisión y override manual
  registrados.

El gate de ship **no puede pasar** todavía: exige `pnpm smoke`, que no existe, más
un fallback completo y un ensayo. Eso es correcto para este punto.

## Riesgos abiertos

- No existe evidencia de audio/transcript real. El backend solo prueba la
  emisión segura del token y la degradación.
- La cuota global es atómica pero vive en un solo proceso y se reinicia. Para
  despliegue público debe usarse un worker y un spend cap externo; Origin no es
  autenticación.
- La frontera de contratos solo se sostiene si el repositorio del frontend
  consume `product/contracts/schemas`. Si los copia a mano, la deriva vuelve a ser
  posible y ninguna prueba la detecta.
- El intento fallido del fixture se registra contra `security-iam-fundamentals`,
  no contra `security-iam-vs-kms`, para que la inserción de la intervención sea
  legítima; el test del camino juzgado fija esa relación deliberada.

## Primary acceptance scenario

Given CloudPath está desplegado y el perfil de demostración está disponible,
when el usuario completa la entrevista, abre una microlección y responde
incorrectamente con confianza alta,
then el mapa inserta `IAM vs KMS`, explica la confusión y muestra una fuente
oficial de AWS sin exceder dos minutos.
