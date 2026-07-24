# CloudPath screen briefs

## 1. Landing and certification selection

### User question

“¿Esta plataforma entiende mi problema y puedo comenzar rápido?”

### Required content

- Working logo and CloudPath name.
- One-sentence value proposition.
- AWS Certified Cloud Practitioner as the only active certification.
- Primary CTA to start the interview.
- Short privacy/cost note: the interview lasts at most five minutes.
- GitHub/open-source link.

### Acceptance

- The user can identify the product purpose in five seconds.
- No false suggestion that other certifications are implemented.
- One dominant CTA.

## 2. Realtime voice interview

### User question

“¿Está escuchando, qué entendió y puedo recover if voice fails?”

### Required content

- Orb state, waveform, timer, microphone control.
- Current question and confirmed transcript.
- Text fallback.
- Progressive learner-signal chips.
- Incomplete map that grows with evidence.
- End-interview action after sufficient information is captured.

### Acceptance

- Listening, interpreting, and speaking states are visually distinct.
- Captions make the full interaction understandable without audio.
- The map changes at least twice during the demo.

## 3. Personalized learning map

### User question

“¿Qué estudio ahora, why this order, and how long will it take?”

### Required content

- Domain nodes and prerequisite edges.
- Node state, format, and estimated minutes.
- Learner constraints summary.
- One next action.
- Explanation affordance.
- Status legend.

### Acceptance

- Current activity is obvious.
- Gap and mastery are not represented by color alone.
- At 80% zoom, every node title remains readable.

## 4. MCP-grounded microlesson

### User question

“¿Esta explanation is current, trustworthy, and adapted to me?”

### Required content

- One learning objective.
- Concise concept contrast.
- Practical example.
- Official AWS source badge, retrieval date, and outbound link.
- Personalization note.
- One assessment CTA.

### Acceptance

- Source provenance is visible before scrolling.
- The lesson can be completed in under four minutes.
- Cached/fallback content can replace live MCP output without changing layout.

## 5. Assessment and confidence

### User question

“¿Puedo demonstrate what I know and express uncertainty?”

### Required content

- Single multiple-choice question.
- Confidence control after answer selection.
- Submit action.
- Accessible keyboard focus and labels.

### Acceptance

- No correctness styling appears before submission.
- Both answer and confidence are required.
- Submission provides immediate deterministic feedback.

## 6. Recalibrated route

### User question

“¿Qué cambió, why, and what should I do next?”

### Required content

- Visible old-to-new route transition.
- New remediation node.
- One-sentence reason.
- Updated mastery evidence.
- Start-remediation CTA.
- Option to keep the prior route.

### Acceptance

- A still screenshot explains the adaptation.
- The full transition settles in under one second after classification.
- No confetti, punishment language, or opaque readiness score.

## Required non-happy states

- Microphone permission denied.
- Gemini Live unavailable.
- AWS Knowledge MCP timeout.
- Claude plan generation timeout.
- Empty or malformed structured response.
- Reduced-motion preference.

Each error must preserve a usable path: text interview, cached content, seeded
demo profile, or static map.
