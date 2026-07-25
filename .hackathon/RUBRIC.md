# Rubric evidence map

Ningún requisito juzgado está cumplido: la fase completada es preparación, no
desarrollo. La columna de estado distingue entre el insumo ya verificado y el
recorrido visible que falta, porque un insumo listo no es evidencia de requisito.

| Requirement | Must/bonus | Acceptance evidence | Insumo verificado hoy | Owner | Status |
| --- | --- | --- | --- | --- | --- |
| Repositorio open source y URL pública | Must | README, licencia y smoke sobre HTTPS | LICENSE MIT y READMEs presentes; `pnpm check:setup` PASS | Lead | Parcial: falta URL pública |
| Entrevista de voz en tiempo real | Must | Conversación audible y transcript; fallback escrito | El adaptador conserva un contrato legado `v1alpha`; la guía vigente usa `liveConnectConstraints`, Live `v1beta` y otro modelo. La ruta no está montada y falta prueba de navegador | Lead | Pendiente |
| Perfil personalizado | Must | Perfil visible derivado de las respuestas | Contrato `LearnerProfile` y su esquema exportado | Lead | Pendiente |
| Ruta visual Cloud Practitioner | Must | Mapa React Flow de 6–10 nodos | Blueprint de 25 nodos con prerrequisitos cerrados; ruta demo de 8 nodos validada | Lead | Pendiente: sin UI |
| Microlección y evaluación | Must | Recorrido `IAM vs KMS` y un intento registrado | Fixture de lección con pregunta, explicación y fuente, más el intento incorrecto con confianza alta | Lead | Pendiente: sin endpoint |
| Adaptación explicable | Must | Inserción animada, motivo y `routeVersion` nuevo | Matriz curada y motor determinista con 21 pruebas, incluido el rechazo de parches de versión antigua | Lead | Pendiente: sin montar |
| Fuente AWS oficial | Must | `SourceRef` visible con URL y fecha | Catálogo de 22 nodos en host `amazon.com`; las cuatro URLs antes cuestionadas respondieron HTTP 200 | Lead | Pendiente: falta evidencia visible |
| Demo reproducible en dos minutos | Must | Ensayo cronometrado y grabación de respaldo | Ninguno | Lead | Pendiente |

## Evidencia de la preparación

Comandos ejecutados con evidencia fresca después de corregir los artefactos:

- `pnpm verify -- pnpm check` → mirrors y setup PASS; 25 pruebas del harness.
- `pnpm verify -- pnpm api:test` → 37 pruebas del backend en verde, con una
  advertencia de deprecación Starlette/httpx no bloqueante.
- `pnpm verify -- pnpm contracts:check` → 15 esquemas sincronizados.
- `pnpm hackathon gate scope` → PASS con la decisión y override manual
  registrados.

El gate de ship **no puede pasar** todavía: exige `pnpm smoke`, que no existe, más
un fallback completo y un ensayo. Eso es correcto para este punto.

## Riesgos abiertos

- El adaptador AuthToken usa la forma del discovery legado; debe migrarse a la
  guía vigente (`liveConnectConstraints` + Live `v1beta`). La versión de modelo
  configurada fue retirada y no existe evidencia de audio/transcript.
- La cuota actual se basa en un identificador controlado por el navegador y el
  token consume el contador de preguntas. Hace falta cuota global y un
  presupuesto independiente de sesión de voz antes de exponer la ruta.
- La frontera de contratos solo se sostiene si el repositorio del frontend
  consume `product/contracts/schemas`. Si los copia a mano, la deriva vuelve a ser
  posible y ninguna prueba la detecta.
- El intento fallido del fixture se registra contra `security-iam-fundamentals`,
  no contra `security-iam-vs-kms`, para que la inserción de la intervención sea
  legítima. Ninguna prueba fija esa elección.

## Primary acceptance scenario

Given CloudPath está desplegado y el perfil de demostración está disponible,
when el usuario completa la entrevista, abre una microlección y responde
incorrectamente con confianza alta,
then el mapa inserta `IAM vs KMS`, explica la confusión y muestra una fuente
oficial de AWS sin exceder dos minutos.
