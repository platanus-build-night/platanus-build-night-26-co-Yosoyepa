# CloudPath asset manifest

## Included working assets

| Asset | File | Use | Status |
| --- | --- | --- | --- |
| Logo horizontal | `logo-concept.svg` | Header and landing | Working concept |
| App icon | `app-icon-concept.svg` | Favicon, social preview seed | Working concept |
| Design tokens | `tokens.json` | Open Design and engineering handoff | Approved direction |

## Generate in Open Design

| Artifact | Format | Required variants |
| --- | --- | --- |
| Design-system sheet | 1440 × 1024 PNG/PDF | Color, type, spacing, states |
| Component sheet | 1440 × 1600 PNG/PDF | Default, hover, focus, error, reduced motion |
| Six desktop screens | 1440 × 1024 each | Exact screens from `SCREEN_BRIEFS.md` |
| Two mobile screens | 390 × 844 each | Interview and adaptive map |
| Clickable prototype | Native design file | Demo path only |
| Social preview | 1200 × 630 | Orb + map + tagline |
| Landing hero still | 1600 × 900 WebP | Used if video is unavailable |

## Generate with HyperFrames

| Artifact | Format | Requirement |
| --- | --- | --- |
| Ambient loop | MP4 H.264 | 1920 × 1080, 12 s, silent, seamless, under 3 MB |
| Demo fallback | MP4 H.264 | 1920 × 1080, complete 90 s product path |
| Ambient poster | WebP | Frame 0, under 180 KB |

## Source at implementation time

- Icons: Lucide open-source icon set; do not generate custom pictograms for the
  MVP.
- Fonts: Space Grotesk, Inter, and JetBrains Mono.
- AWS certification/service names: text labels only.
- AWS documentation links: retrieved through the official AWS Knowledge MCP.

## Do not create

- Human or robot mentor avatars.
- AWS logo derivatives.
- Stock photography.
- Achievement badges, coins, trophies, or streak icons.
- Decorative 3D clouds or planets.
