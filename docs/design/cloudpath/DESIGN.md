# CloudPath design system

## Brand foundation

CloudPath turns certification uncertainty into a visible, adaptive route. It
should feel like entering a calm mission-control room with an expert copilot:
precise, intelligent, reassuring, and alive.

The experience is not a generic course dashboard and not a chatbot wrapped in
cards. The learning map is the product. Voice is how the user reveals context;
the map is how the system proves it understood.

### Working proposition

> Habla con tu mentor. Obtén una ruta que cambia contigo.

### Personality

- Precise without sounding institutional.
- Futuristic without science-fiction clichés.
- Encouraging without gamified childishness.
- Technically credible without overwhelming beginners.
- Calm under uncertainty.

### Emotional sequence

1. **Relief:** “No tengo que investigar cómo empezar.”
2. **Recognition:** “Entendió mi experiencia y cómo aprendo.”
3. **Clarity:** “Veo exactamente qué estudiar y en qué orden.”
4. **Trust:** “Puedo entender por qué cambió mi ruta.”
5. **Momentum:** “Sé cuál es mi siguiente actividad.”

## Visual direction: Mission Control

Use a dark, spatial canvas with restrained luminous accents. Information should
appear to be discovered and connected, not placed in a static dashboard.

The interface has three depth levels:

1. Midnight canvas and subtle HyperFrames ambient background.
2. Matte translucent panels with crisp borders.
3. Luminous active nodes, edges, and the voice orb.

Avoid decorating every surface with glow or glass. Luminosity carries semantic
meaning: cyan is active reasoning, violet is adaptation, orange is a learning
gap, and green is demonstrated mastery.

## Color system

| Role | Token | Value | Use |
| --- | --- | --- | --- |
| Canvas | `canvas` | `#070B18` | Primary background |
| Surface | `surface` | `#0F172A` | Panels and map nodes |
| Elevated | `surfaceElevated` | `#111C33` | Drawers and active panels |
| Border | `border` | `#25324A` | Default boundaries |
| Text | `textPrimary` | `#F8FAFC` | Headlines and primary labels |
| Muted text | `textMuted` | `#94A3B8` | Supporting copy |
| Adaptation | `violet` | `#8B5CF6` | AI changes and route recalibration |
| Active | `cyan` | `#22D3EE` | Current step and live signal |
| Gap | `orange` | `#FB923C` | Misconceptions and weak domains |
| Mastery | `green` | `#34D399` | Demonstrated competence |
| Focus | `focus` | `#C4B5FD` | Keyboard focus and selected controls |

Do not use AWS orange as the primary brand color or imitate AWS branding.
AWS may appear only as the certification/content source.

## Typography

- Display and page titles: **Space Grotesk**, weights 500–650.
- Interface and body: **Inter**, weights 400–650.
- Timers, telemetry, percentages, and source metadata: **JetBrains Mono**,
  weights 400–600.

Use sentence case. Avoid all-caps except for metadata labels no longer than
three words.

### Type scale

- Hero: 56/60.
- Display: 40/46.
- Page title: 30/36.
- Section title: 20/28.
- Body: 16/24.
- UI label: 14/20.
- Metadata: 11/16.

## Layout

- Desktop-first artboard: 1440 × 1024.
- Content max width: 1280.
- Outer margin: 40–64.
- Twelve-column grid, 24 gutter.
- Core screen split: voice rail 320–360 px; adaptive canvas uses remaining
  width.
- Panels use 16 or 24 px internal padding.
- Map nodes must have at least 120 px separation and remain legible at 80%
  zoom.
- On mobile, replace the persistent split with tabs: `Mentor` and `Mi ruta`.

## Shape and elevation

- Controls: 10–12 px radius.
- Panels and nodes: 16 px radius.
- Hero containers: 24 px radius.
- Pills: fully rounded.
- Shadows remain subtle and dark.
- Glow belongs only to the orb, selected node, active edge, or recalibration
  notification.

## Core components

### VoiceOrb

A 72–96 px luminous sphere with two soft orbital rings and a compact waveform.
States: idle, listening, interpreting, speaking, unavailable. The orb never
becomes a humanoid avatar.

### TranscriptPanel

Shows the current agent question and the latest user transcript. Interim speech
is muted; confirmed speech is primary. It always exposes a text fallback.

### LearnerSignalChip

Compact evidence captured during the interview, such as `4 semanas`,
`prefiere práctica`, or `experiencia básica`.

### AdaptiveMapNode

Required states:

- Unknown: muted border and no glow.
- Active: cyan edge and status dot.
- Mastered: green dot and compressed route weight.
- Gap: orange pulse and misconception label.
- Adapted: violet entrance and explanation affordance.
- Locked: low contrast with visible prerequisite.

Each node shows domain, activity, duration, and one status. Do not show more
than three lines of text.

### LearningEdge

Default edges are thin and quiet. Active reasoning uses a moving cyan particle.
Newly created remediation uses violet. A gap path uses orange briefly, then
settles to the default state.

### ConfidenceControl

Appears after every assessment answer:

- `Estoy seguro`
- `No estoy seguro`

It must feel like part of the learning evidence, not an optional survey.

### SourceBadge

Shows `Fuente oficial AWS`, retrieval date, and a link to the source. It appears
on every MCP-grounded microlesson.

### RecalibrationToast

Explains a map change in one sentence and offers `Ver por qué`. It does not use
celebratory confetti.

## Iconography

Use Lucide-style 1.75 px outlined icons. Prefer functional symbols: microphone,
route, shield, key, database, calculator, external link, and refresh. Avoid
astronauts, rockets, planets, trophies, flames, and cartoon clouds.

## Imagery

The product should not rely on stock photography. Visual identity comes from
the animated map, voice orb, spatial grid, waveform, and abstract route
particles.

## Background

Use a pre-rendered, silent 12-second HyperFrames loop:

- midnight canvas;
- sparse violet and cyan particles;
- two or three paths forming and dissolving;
- extremely slow parallax;
- no text, icons, logos, stars, nebulae, or literal clouds.

Opacity is 18–24% on the landing screen, 10–14% during the voice interview, and
0–6% behind the active learning map. Provide a still poster and disable motion
when `prefers-reduced-motion` is enabled.

## Motion principles

Motion explains state:

- Discovery: node scale/fade, 450–550 ms.
- Connection: path draws, 700–900 ms.
- Gap: one orange pulse, not an infinite alarm.
- Recalibration: old route fades, new node enters, layout settles within
  900 ms.
- Hover: 120–160 ms.
- Drawer and page transitions: 220–280 ms.

Use `cubic-bezier(0.2, 0.9, 0.2, 1)` for node entrances and spring motion with
low bounce for layout changes.

## Accessibility

- Minimum body-text contrast: WCAG AA.
- Never encode status by color alone; pair color with icon or label.
- Keyboard-accessible map nodes and controls.
- Visible focus ring using `focus`.
- Captions remain visible during all voice interactions.
- Text input is always available as a fallback.
- Reduced-motion mode replaces path particles with static highlighted edges.

## Anti-patterns

- Generic card-grid dashboard as the main experience.
- Chat bubbles occupying the center of the page.
- Excessive glassmorphism or glow.
- Multiple competing gradients.
- 3D objects that do not encode learning information.
- Progress represented only as a global percentage.
- Fake metrics, streaks, leaderboards, XP, badges, or social features.
- Claims that the product guarantees passing the certification.
