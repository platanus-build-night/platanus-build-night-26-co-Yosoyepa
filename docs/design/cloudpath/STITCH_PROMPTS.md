# Google Stitch prompt pack

Generate the screens in order. Keep the accepted result from each screen as
visual context for the next.

## Global context

Design a desktop-first responsive web product called CloudPath for
Spanish-speaking developers preparing for AWS Certified Cloud Practitioner.
The product conducts a realtime voice interview, creates a personalized
learning map, and visibly recalibrates the route after strengths or
misconceptions are detected.

Visual direction: calm cinematic mission control, not a generic dashboard.
Midnight background #070B18, matte surfaces #0F172A, crisp borders #25324A,
primary violet #8B5CF6, active cyan #22D3EE, gap orange #FB923C, mastery green
#34D399, white text #F8FAFC, muted text #94A3B8. Space Grotesk headings, Inter
body, JetBrains Mono metadata. Use a luminous abstract voice orb, no humanoid
avatar. Avoid excessive glassmorphism, neon gaming aesthetics, stock photos,
astronauts, rockets, generic card grids, fake metrics, XP, badges, and AWS
console imitation.

## Screen 1 — Landing

Create a 1440 × 1024 landing screen for CloudPath using the global context.
Headline: “Tu ruta a AWS no debería empezar con otra pestaña.” Supporting copy:
“Habla con un mentor, descubre qué dominas y recibe un plan que cambia contigo.”
Primary CTA: “Diseñar mi ruta”. Show one selected certification card: “AWS
Certified Cloud Practitioner”, marked “Experiencia disponible”. Include a
subtle abstract animated-route background keyframe and a small open-source
GitHub link. The composition must have one dominant action and preview the
learning map without resembling a dashboard.

## Screen 2 — Voice interview

Create the CloudPath realtime interview screen. Use a 340 px left rail for the
voice mentor and a large adaptive-map canvas on the right. The left rail
contains a luminous orb, waveform, “Escuchando”, live captions, microphone
control, “Prefiero escribir”, and timer 02:14 / 05:00. Show the agent question:
“Explícame con tus palabras para qué usarías IAM.” Show the learner response
and progressive chips: “4 semanas”, “prefiere práctica”, “experiencia básica”.
On the right, show an incomplete map where Cloud Concepts, Security, Pricing
and Core Services are appearing progressively. Do not show a central chat
window.

## Screen 3 — Personalized route

Create the main CloudPath learning-map screen after the interview. The map is
the focal point and uses connected nodes for AWS Cloud Practitioner domains.
Show Cloud Concepts as mastered, Security as active, IAM as a gap, Pricing as
strong, and Core Services as next. Each node includes an activity type and
minutes. A slim side summary says “4 semanas · 5 h/semana · ruta práctica”.
Primary CTA: “Continuar con IAM”. Secondary action: “Ver por qué esta ruta”.
Use a small legend for mastered, active, gap and adaptation.

## Screen 4 — MCP-grounded microlesson

Create a focused microlesson drawer or page titled “IAM vs. KMS: acceso no es
cifrado”. Include a concise visual comparison with two columns, one practical
scenario, and a three-minute estimate. Show a badge “Fuente oficial AWS”, a
retrieval date, and an “Abrir documentación” link. Include a quiet note:
“Adaptado a tu preferencia por ejemplos prácticos.” Primary CTA: “Probar lo que
entendí”. Keep the learning map visible but subdued behind the lesson.

## Screen 5 — Assessment and confidence

Create an assessment screen connected to the IAM lesson. Question: “¿Qué
servicio administra usuarios, roles y permisos en AWS?” Options: IAM, KMS, S3,
CloudTrail. After selecting KMS, require a second choice: “Estoy seguro” or “No
estoy seguro”. Primary CTA: “Comprobar respuesta”. Make confidence feel like
learning evidence, not a survey. Keep source access available and avoid
red/green correctness before submission.

## Screen 6 — Recalibration

Create the route immediately after an incorrect high-confidence answer. The IAM
node pulses orange once. A new violet node enters: “IAM Policy Lab · 6 min”.
Show the explanation: “Detectamos una confusión entre control de acceso y
cifrado. Añadimos un contraste visual y una práctica antes de repetir IAM.”
Show the old route fading and the new route becoming active. Primary CTA:
“Iniciar práctica guiada”. Secondary action: “Mantener mi ruta anterior”.
Recalibration must be understandable in a single screenshot.

## Mobile refinement

Convert the accepted voice interview and learning-map screens to 390 × 844.
Use tabs “Mentor” and “Mi ruta” instead of a persistent split. Keep the live
captions and text fallback accessible. The map may pan and zoom but the current
node and next action must remain visible without zooming.
