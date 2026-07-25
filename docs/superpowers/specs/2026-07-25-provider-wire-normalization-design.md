# Diseño: normalización tolerante de respuestas de proveedores

## Objetivo

Reducir los fallos de Claude y MiniMax causados por variaciones recuperables en
sus respuestas estructuradas, sin relajar la validación de seguridad ni el
contrato público de CloudPath.

El éxito significa que diferencias como `camelCase`, campos adicionales,
texto opcional ausente o una operación defectuosa no invalidan una respuesta
que todavía contiene una adaptación o lección segura y utilizable. Los errores
de cuota, autenticación, red, timeout o una respuesta sin contenido recuperable
siguen activando el siguiente proveedor.

## Arquitectura

La integración tendrá dos fronteras Pydantic:

1. Un modelo privado de entrada o `WireDraft`, tolerante a defectos de forma.
2. El modelo canónico existente, estricto y utilizado por los servicios.

El `WireDraft` nunca se devuelve a la interfaz ni modifica directamente una
ruta. Su única responsabilidad es normalizar la respuesta del proveedor. La
salida normalizada debe pasar luego por los modelos canónicos y por la
hidratación del servidor contra el blueprint y el catálogo local.

```text
Claude o MiniMax
        |
        v
WireDraft tolerante
        |
        v
normalización por campo y operación
        |
        v
Draft canónico estricto
        |
        v
validación de IDs, formatos y catálogo local
        |
        v
respuesta pública
```

## Adaptaciones

El esquema presentado al proveedor seguirá siendo explícito y preferirá el
formato canónico. La lectura local será más tolerante:

- Aceptará nombres de campos en `snake_case` y `camelCase`.
- Ignorará campos adicionales.
- Seleccionará una llamada a la herramienta esperada aunque la respuesta
  también contenga bloques de texto.
- Validará cada operación de manera independiente.
- Conservará las operaciones que puedan convertirse al modelo canónico.
- Descartará operaciones incompletas, desconocidas o con tipos inválidos.
- Generará copy seguro del servidor cuando falten diagnóstico o justificación.
- Rechazará la respuesta si no queda ninguna operación recuperable.

La hidratación existente seguirá verificando que los nodos pertenezcan a la
ruta o al conjunto elegible, que los prerrequisitos existan, que los formatos
sean compatibles y que los límites públicos se respeten.

No se corregirán silenciosamente IDs inventados ni se convertirán operaciones
semánticamente ambiguas. Tampoco se aceptarán URLs o contenido que exceda los
límites públicos.

## Lecciones

Las lecciones usarán la misma separación entre entrada tolerante y modelo
canónico:

- `content` y `activity` admitirán aliases conocidos.
- Los campos adicionales se ignorarán.
- Una pregunta defectuosa será descartada sin perder contenido y actividad
  válidos.
- Si falta una actividad, el servidor generará una instrucción breve y segura.
- URLs, contenido vacío y texto fuera de límites seguirán siendo inválidos.
- La respuesta completa se rechazará cuando no exista contenido pedagógico
  recuperable.

## Selección de herramienta

El extractor buscará bloques `tool_use` con el nombre esperado. Si existe uno,
intentará normalizarlo. Si existen varios, elegirá el primer bloque que pueda
convertirse de forma segura al modelo canónico. Los bloques de texto y las
herramientas desconocidas no se interpretarán como datos.

Una respuesta sin una llamada válida a la herramienta continuará siendo un
`ProviderResponseRejected`, permitiendo un reintento acotado y luego el
fallback al siguiente proveedor.

## Observabilidad y seguridad

Los logs incluirán únicamente categorías seguras:

- `missing_expected_tool`
- `wire_payload_invalid`
- `operation_discarded`
- `question_discarded`
- `no_recoverable_content`

No se registrarán respuestas del proveedor, prompts, textos del estudiante,
detalles completos de validación ni credenciales.

La normalización no cambia los presupuestos, timeouts ni rate limits. Tampoco
convierte errores de autenticación, cuota o red en errores reintentables de
formato.

## Pruebas

Se cubrirán como mínimo estos escenarios:

- Payload canónico sin cambios.
- Aliases `camelCase`.
- Campos adicionales ignorados.
- Una operación válida junto a otra inválida.
- Todas las operaciones inválidas.
- Varios bloques con una herramienta válida.
- Diagnóstico o justificación ausente.
- Pregunta de lección inválida con contenido recuperable.
- URLs rechazadas.
- Error del SDK no reintentado como error de formato.
- Contratos públicos sin cambios.
- Flujo completo de creación de ruta y recalibración.

## Criterios de aceptación

- Las variaciones recuperables producen `degraded: false`.
- Ningún ID, URL, fuente o nodo no autorizado llega al contrato público.
- Claude y MiniMax comparten la misma normalización.
- Solo una respuesta sin contenido recuperable se clasifica como rechazo de
  formato.
- Los tests del backend, contratos y smoke tests permanecen en verde.
