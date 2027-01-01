# Destination lesson migration

The destination repository, [`prafullkherde/code-examples`](https://github.com/prafullkherde/code-examples),
is moving from one broad `examples/` collection to explicit learning tracks.

## Canonical publishing policy

| Lesson type | Canonical collection |
|---|---|
| Angular, React, Next.js, or shared UI | `ui-lessons/<track>/` |
| AI application or operations | `ai-lessons/` |
| Architecture | `architecture-lessons/` |
| Docker or Kubernetes | `platform-lessons/` |
| Java or Python syllabus | `roadmap-lessons/` |
| General repository-discovery examples | `examples/` |

New track generators already publish to their canonical collections. The
general repository-discovery workflow remains on `examples/` because those
lessons are sourced from the finder rather than from a framework syllabus.

## Migration rules

- Keep old links readable while migration is in progress.
- Do not duplicate a lesson solely to change its path.
- Preserve `source.json` provenance when moving a lesson.
- Update the destination README link in the same change.
- Mark each new lesson as `conceptual`, `framework-specific`, or `capstone`.
- Use a real framework capstone when the learning objective depends on
  framework runtime behavior.
