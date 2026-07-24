# Master prompt for Open Design

Use the attached `DESIGN.md`, `tokens.json`, `SCREEN_BRIEFS.md`,
`COPY_DECK.md`, `MOTION_BRIEF.md`, `logo-concept.svg`, and
`app-icon-concept.svg` as authoritative project context.

Design a coherent, high-fidelity, desktop-first responsive web application for
**CloudPath**, an adaptive AWS Certified Cloud Practitioner study planner.

## Product objective

People preparing for a certification often lose time researching what to
study, in what order, and which format fits them. CloudPath conducts a short
realtime voice interview, infers learning preferences and prior knowledge,
creates a visible study map, and recalibrates the route when evidence reveals a
strength, uncertainty, or misconception.

The product must be immediately understandable to a non-expert during a
two-minute hackathon demo. The central proof is not chat; it is the learning map
changing for an explicit reason.

## Audience

- Primary: Spanish-speaking developers and early-career cloud professionals.
- They know basic technical vocabulary but may be new to AWS.
- They are anxious about where to start and skeptical of generic AI study
  plans.

## Required deliverables

Create one cohesive project containing:

1. A visual design-system sheet.
2. A reusable component sheet with every state defined in `DESIGN.md`.
3. Six linked desktop screens at 1440 × 1024:
   - landing and certification selection;
   - realtime voice interview;
   - personalized learning map;
   - MCP-grounded microlesson;
   - assessment and confidence capture;
   - recalibrated route with explanation.
4. Responsive variants for the voice interview and learning map at 390 × 844.
5. A clickable prototype path matching the demo sequence.
6. A still keyframe describing the HyperFrames background composition.

## Visual direction

Follow **Mission Control** exactly:

- midnight spatial canvas;
- matte translucent panels;
- restrained violet and cyan luminosity;
- orange only for learning gaps;
- green only for demonstrated mastery;
- Space Grotesk, Inter, and JetBrains Mono;
- voice orb instead of a humanoid avatar;
- map nodes and animated relationships as the dominant visual language.

The UI should feel authored, editorial, and technically credible. It must not
look like a generic SaaS dashboard, online course marketplace, AWS console
clone, or neon gaming interface.

## Interaction requirements

- During the interview, learner-signal chips appear progressively beside the
  transcript.
- The map begins incomplete and gains nodes as evidence is collected.
- A misconception must visibly produce an orange gap state.
- Recalibration must add a violet remediation node and explain why it appeared.
- Every AWS MCP-derived lesson must display an official-source badge, source
  URL affordance, and retrieval date.
- Voice controls always include captions and a text fallback.
- Assessment requires both an answer and a confidence choice.

## Content

Use the exact Spanish copy from `COPY_DECK.md`. Use realistic AWS Cloud
Practitioner domains and examples. Do not invent pass rates, readiness scores,
social proof, testimonials, streaks, leaderboards, or additional
certifications.

## Scope

Do not add authentication, payments, community, course authoring, notebooks,
cloud sandboxes, remote IDEs, calendars, or notifications. Navigation may only
contain `Mi ruta`, `Fuentes`, and `GitHub`, plus the CloudPath logo.

## Quality checks

Before finalizing:

- Verify the map remains the visual focal point.
- Verify all colors preserve their semantic meaning.
- Verify the voice experience is usable with captions only.
- Verify each screen contains one dominant action.
- Verify status is never encoded by color alone.
- Verify the route-change explanation is visible without opening a modal.
