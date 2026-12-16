# UI code implementation

This is the UI-focused companion to
[`roadmap-impl`](../roadmap-impl/README.md). The existing roadmap workflow
only generates Java and Python lessons, so it cannot cover Angular or React.
This subproject tracks a dedicated Angular/React syllabus and produces one
small, runnable TypeScript lesson per successful run.

## What this covers

The syllabus in [`syllabus.json`](syllabus.json) is deliberately split into
focused lessons instead of claiming that one example teaches an entire
framework:

| Area | Angular coverage | React coverage |
| --- | --- | --- |
| Runtime and reactivity | Ivy concepts, Default vs OnPush change detection, Zone.js, Signals | render/reconciliation concepts, hooks, concurrent-safe external-store patterns |
| TypeScript | ES6+, generics, utility types, decorators | shared TypeScript foundations |
| Architecture | Module Federation/Native Federation, SSR/SSG with Universal or AnalogJS | Module Federation, SSR/SSG with React frameworks |
| State and APIs | RxJS, NgRx/Component Store, REST/GraphQL/BFF | hooks, RxJS interop, REST/GraphQL/BFF |
| Testing | Jest and Playwright component/E2E strategy | Jest and Playwright component/E2E strategy |
| Tooling and standards | Angular CLI, Schematics, Webpack/Vite/Nx, Web Components/Shadow DOM | Vite/Webpack/Nx, Web Components/Shadow DOM |
| Delivery | AWS Amplify, S3, CloudFront, CI/CD | AWS Amplify, S3, CloudFront, CI/CD |

The catalog is a learning path, not a production application. A generated
lesson may use a small framework-free or framework-specific example so that it
can run in CI. It does not by itself prove mastery of Angular internals,
React's renderer, browser compatibility, cloud operations, or production
micro-frontends. Those require progressively larger capstone applications and
deployment exercises.

## Workflow contract

`daily_ui_example.py` follows the same generate → secret-free test → publish
shape as the roadmap workflow:

1. Select the first unused safe syllabus topic.
2. Ask the configured model for exactly one original TypeScript lesson.
3. Validate the package, README, dependency allowlist, and source safety.
4. Run `npm install --ignore-scripts`, `npm run typecheck`, and `npm test`
   without secrets.
5. On the default branch, publish the tested lesson to
   `ui-lessons/` in `code-examples` and record the topic only after testing.

The generated package is intentionally constrained: it may use approved
Angular, React, RxJS, Jest, Playwright, Vite, Webpack, and TypeScript
packages, but it may not access credentials, the filesystem, child processes,
or arbitrary network endpoints. Browser-based E2E lessons should use
deterministic local fixtures; installing browser binaries is a separate
capstone concern.

## Local checks

```bash
cd repo-example-impl/ui-code-impl
python -m unittest -v
```

Generation requires `GROQ_API_KEY_FOR_CODE_EXAMPLES`:

```bash
python daily_ui_example.py generate \
  --output-dir generated-ui-lesson \
  --state tracker_state.json
```

The generator does not publish on its own. The workflow tests its artifact in
a separate job without secrets, then calls `publish` only after those checks
pass.
