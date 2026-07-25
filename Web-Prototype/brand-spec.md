# CloudPath — especificación de marca (prototipo)

## Sistema en una frase

Un centro de control oscuro y espacial donde la luminosidad es semántica: el
canvas es medianoche, los paneles son mate y translúcidos, y el color solo
aparece para decir algo — cyan razona, violeta adapta, naranja marca brechas y
verde confirma dominio.

## Tokens de color

Los CSS usan los hex exactos de `tokens.json` en `:root`; los valores OKLch son
la referencia de diseño equivalente.

| Token CSS     | Hex       | OKLch                          | Rol |
| ------------- | --------- | ------------------------------ | --- |
| `--bg`        | `#070B18` | `oklch(0.1529 0.0289 268.91)`  | Canvas principal |
| `--surface`   | `#0F172A` | `oklch(0.2077 0.0398 265.75)`  | Paneles y nodos del mapa |
| `--fg`        | `#F8FAFC` | `oklch(0.9842 0.0034 247.86)`  | Texto principal |
| `--muted`     | `#94A3B8` | `oklch(0.7107 0.0351 256.79)`  | Texto secundario |
| `--border`    | `#25324A` | `oklch(0.3171 0.0467 262.19)`  | Límites y divisores |
| `--accent`    | `#8B5CF6` | `oklch(0.6056 0.2189 292.72)`  | Adaptación / acción primaria |

Tokens semánticos adicionales (misma fuente): `--cyan #22D3EE` (activo),
`--orange #FB923C` (brecha), `--green #34D399` (dominio), `--focus #C4B5FD`
(foco de teclado), `--elevated #111C33` (paneles activos).

## Tipografía

- Display / títulos: `'Space Grotesk', 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif` (pesos 500–650).
- Cuerpo / interfaz: `'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', system-ui, sans-serif` (pesos 400–650).
- Telemetría, timers y metadatos: `'JetBrains Mono', ui-monospace, 'SF Mono', Menlo, Consolas, monospace` (pesos 400–600).

Las tres familias se cargan desde Google Fonts con fallbacks de sistema.

## Reglas observadas

1. **La luminosidad es semántica, nunca decorativa.** El glow solo pertenece al
   orbe de voz, al nodo activo, al nodo adaptado y al aviso de recalibración;
   cyan/violeta/naranja/verde codifican estado y siempre van acompañados de
   icono o texto.
2. **Ningún estado depende solo del color.** Leyenda con muestra + etiqueta,
   prerequisitos con icono de candado, foco de teclado visible con `--focus`.
3. **El movimiento explica cambios de estado.** Hover 140 ms, paneles 250 ms,
   nodos 520 ms, edges 820 ms, recalibración ≤ 900 ms, easing
   `cubic-bezier(0.2, 0.9, 0.2, 1)`; `prefers-reduced-motion` sustituye todo
   por fades de 150 ms y edges estáticos.
4. **Prohibido el relleno.** Sin fotos de stock, avatares, nubes o planetas
   decorativos, métricas inventadas, XP, badges de logro, leaderboards ni
   promesas de aprobación garantizada.
5. **Una sola fuente de verdad por dato.** El copy de interfaz sale de
   `COPY_DECK.md`, los colores de `tokens.json` y los assets SVG son copias
   locales en `assets/` (sin hotlinks).
