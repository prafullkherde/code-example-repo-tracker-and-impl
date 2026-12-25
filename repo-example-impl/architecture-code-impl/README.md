# Architecture lesson implementation track

This is the separate daily track for system and solution architecture lessons.
It publishes small, deterministic lessons to
`prafullkherde/code-examples/architecture-lessons/`.

The track is intentionally different from the architecture portfolio. A lesson
demonstrates one architecture technique with a runnable model and a focused
case study; it does not claim production scale or customer-specific experience.

## Initial syllabus

The first syllabus covers:

1. System context and C4 context/container/component views.
2. Bounded contexts and ownership boundaries.
3. API contracts and compatibility.
4. Architecture decision records and trade-offs.
5. Failure modes, resilience, and graceful degradation.
6. Observability, correlation, and operational evidence.
7. Security and trust boundaries.
8. Scalability and capacity assumptions.
9. Migration and strangler strategies.
10. Verification matrices and acceptance evidence.

Every lesson must include a case study with Problem, Context, Decision,
Implementation, Validation, Trade-offs, and Limitations sections.

## Delivery boundary

The generator will use fixture data and standard-library implementations by
default. Real infrastructure, credentials, customer data, and private project
details remain outside this track. Larger capstones belong in
`architecture-portfolio` or a dedicated public project.
