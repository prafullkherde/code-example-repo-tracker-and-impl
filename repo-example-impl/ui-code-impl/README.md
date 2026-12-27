# UI code implementation

This is the UI-focused companion to
[`server-code-impl`](../server-code-impl/README.md). The existing server-code workflow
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

The catalog now includes dedicated entries for Native Federation, Universal/
AnalogJS SSR boundaries, NGXS, React Server Components, React external-store
state, TypeScript decorators, Nx monorepos, Node/NestJS BFFs, and Playwright
component/E2E testing. This is broad syllabus coverage from fundamentals
through current architecture topics, not proof that every topic has already
been implemented as a lesson.

The catalog is a learning path, not a production application. A generated
lesson may use a small framework-free or framework-specific example so that it
can run in CI. It does not by itself prove mastery of Angular internals,
React's renderer, browser compatibility, cloud operations, or production
micro-frontends. Those require progressively larger capstone applications and
deployment exercises.

## Coverage status

The generator is ready to cover all catalog entries in order, but coverage is
incremental: one topic is generated per successful run and recorded in
`tracker_state.json` only after its tests pass. Production capstones are still needed for full Angular/React mastery, including
a real Angular/React application, a federated workspace, an SSR/SSG deployment,
a browser E2E suite, an Nx monorepo, a NestJS BFF, and an AWS deployment with
cache invalidation.

## Workflow contract

`daily_ui_example.py` follows the same generate → secret-free test → publish
shape as the server-code workflow:

1. Select the first unused safe syllabus topic.
2. Ask the configured model for exactly one original TypeScript lesson.
3. Validate the package, README, dependency allowlist, and source safety.
4. Run `npm install --ignore-scripts` and `npm run typecheck` without secrets.
5. Run repository-owned behavioral contract tests before the model-authored
   Jest tests. Contract tests are authoritative for topics that define a
   contract; generated tests remain explanatory coverage.
6. On a validation failure, retain the generated lesson and concise failure
   report as workflow artifacts. The generator makes at most one corrective
   model request for structural or contract-shape validation; generated code
   is never executed while the API secret is available.
7. On the default branch, publish the tested lesson to the
   `ui-lessons/<track>/` collection in `code-examples` and record the topic only
   after testing. The destination PR must stage the full generated lesson along
   with its index and tracker update, or publication fails. Manual runs publish
   by default; disable `publish` only for
   a test-only run.
8. Add a generated `case-study.md` containing Problem, Context, Decision,
   Implementation, Validation, Trade-offs, and Limitations.

The generated package is intentionally constrained: lessons use pure
TypeScript models plus Jest, so they can run reliably in Node without a
browser, credentials, filesystem, child processes, or arbitrary network
endpoints. The README explains the corresponding Angular or React production
concept. Browser-based E2E lessons, real framework bootstrapping, and cloud
deployment are separate capstone concerns.

The generator owns `package.json` and `tsconfig.json`, including the
`ts-jest` preset and Jest type definitions. Groq only supplies the README,
implementation, and test source, so a malformed package response cannot
reintroduce the previous Jest parser failure.

The syllabus can define a focused, repository-owned behavioral contract.
The initial Angular change-detection contract checks initial rendering,
Default-strategy mutation, and OnPush reference identity. This is intentionally
not a full Angular conformance suite; production framework behavior belongs in
separate capstone projects.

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

### Problem-first and video-ready lesson contract

Every UI lesson starts with **Problem to solve** before introducing the
Angular, React, or TypeScript concept. The README includes a **Mental model**
diagram, direct **Code map** links to `src/index.ts` and
`tests/index.test.ts`, and **Evidence and sources** explaining which syllabus
URL supports each problem or solution claim. Source material remains reference
evidence; generated code stays original and pure TypeScript.

Each lesson also includes a **Video storyboard** with 3–5 scenes. Every scene
has narration, a visual/text prompt, and a code moment, making the README
sufficient input for a future short educational video-script or clip
generator. These fields are validated before the lesson can be tested or
published.
