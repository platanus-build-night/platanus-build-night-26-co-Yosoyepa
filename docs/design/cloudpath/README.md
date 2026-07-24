# CloudPath visual identity kit

CloudPath is the working product name for the hackathon prototype. The identity
can be renamed without changing the visual system.

## Approved direction

- Product: adaptive preparation for AWS Certified Cloud Practitioner.
- Visual direction: Mission Control.
- Core interaction: a realtime voice mentor progressively creates and
  recalibrates a learning map.
- Runtime map: React Flow plus Motion.
- Ambient background: a pre-rendered HyperFrames loop.
- Product language: Spanish first.

## Files

- `DESIGN.md`: authoritative visual and interaction system. Give this file to
  Open Design as the brand context.
- `OPEN_DESIGN_PROMPT.md`: master generation prompt for the complete mockup set.
- `STITCH_PROMPTS.md`: compact prompts for generating each screen separately in
  Google Stitch.
- `SCREEN_BRIEFS.md`: required content, states, and acceptance criteria per
  screen.
- `MOTION_BRIEF.md`: motion language and HyperFrames background storyboard.
- `COPY_DECK.md`: approved Spanish interface copy.
- `ASSET_MANIFEST.md`: required assets and export formats.
- `tokens.json`: machine-readable design tokens.
- `logo-concept.svg`: editable working logo.
- `app-icon-concept.svg`: editable working app icon.

## Suggested Open Design workflow

1. Add `DESIGN.md`, `SCREEN_BRIEFS.md`, `COPY_DECK.md`, `tokens.json`, and the
   SVG files to the project context.
2. Paste `OPEN_DESIGN_PROMPT.md` as the first instruction.
3. Generate the component sheet before the screens.
4. Generate the six desktop screens.
5. Ask for responsive variants only after the desktop flow is coherent.
6. Export images at 1440 × 1024 for review and a Figma-compatible artifact if
   available.

## Suggested Stitch workflow

1. Start with the global context in `STITCH_PROMPTS.md`.
2. Generate one screen at a time in the listed order.
3. Keep the first accepted screen as visual context for the next generation.
4. Do not ask Stitch to invent new features or navigation.
