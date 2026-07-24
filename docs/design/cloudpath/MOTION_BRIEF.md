# CloudPath motion and HyperFrames brief

## Motion thesis

Movement is evidence. Nothing animates merely to look futuristic.

### Semantic motions

- A discovered learner signal drifts from the transcript into the map.
- A relevant relationship carries one cyan particle.
- A misconception produces a single orange pulse.
- A remediation node enters in violet and pushes adjacent nodes into their new
  layout.
- A mastered node settles into green and its path becomes quieter.

## HyperFrames background deliverable

Create a silent, seamless 12-second, 1920 × 1080 loop at 24 fps.

### Composition

- Base color `#070B18`.
- Sparse fine grid at no more than 8% opacity.
- Ten to fourteen tiny particles in violet and cyan.
- Two curved routes slowly form, intersect once, and dissolve.
- One diffused violet light source in the upper-left quadrant.
- One diffused cyan source near the right edge.
- Slow depth/parallax movement no greater than 12 px across the loop.
- First and final frames must be visually identical.

### Negative direction

- No text or product logo.
- No stars, galaxies, clouds, planets, rockets, or lens flares.
- No rapid particle field.
- No camera zoom.
- No orange or green; those colors are reserved for product state.
- No high-contrast detail behind likely text regions.

### Export

- Primary: H.264 MP4, 1920 × 1080, target under 3 MB.
- Secondary: 1440 × 1024 crop for design mockups.
- Poster: WebP still from frame 0, target under 180 KB.
- Mobile poster: 390 × 844, no video required for the MVP.

## HyperFrames generation prompt

Create a deterministic, seamless 12-second HTML motion composition for a
premium adaptive-learning web product named CloudPath. The scene is an abstract
mission-control data space, not outer space. Use a midnight #070B18 background,
a barely visible technical grid, sparse violet #8B5CF6 and cyan #22D3EE
particles, and two elegant curved learning routes that slowly draw, intersect,
and dissolve. Maintain large quiet regions for foreground interface text. Use
subtle CSS/GSAP motion with slow editorial easing and no sudden acceleration.
The first and last frame must match exactly. No text, logo, stars, planets,
clouds, rockets, lens flares, orange, green, camera zoom, or dense particle
fields. Render at 1920×1080, 24 fps, H.264 MP4, and target a file under 3 MB.

## Product animation timing

| Event | Duration | Behavior |
| --- | ---: | --- |
| Hover/focus | 140 ms | Opacity or 1–2 px elevation |
| Panel transition | 250 ms | Fade with 8 px translation |
| Node discovery | 520 ms | Scale 0.82 → 1 and fade |
| Edge drawing | 820 ms | SVG path reveal |
| Layout recalibration | 900 ms max | Low-bounce spring |
| Gap signal | 600 ms | One orange pulse |
| Recalibration toast | 3.5 s | Enter, dwell, dismiss |

## Reduced motion

- Replace node scale with a 150 ms fade.
- Replace moving edge particles with a static cyan stroke.
- Replace route re-layout with an immediate position change plus a highlighted
  “Ruta actualizada” banner.
- Use the poster image instead of the background video.
