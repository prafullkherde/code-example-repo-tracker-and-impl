# Server-code implementation

This independent subproject uses the live Java and Python syllabus topics from
[`nilbuild/developer-roadmap`](https://github.com/nilbuild/developer-roadmap),
plus live project references from
[`project-based-learning`](https://github.com/practical-tutorials/project-based-learning)
and [`build-your-own-x`](https://github.com/codecrafters-io/build-your-own-x).
Each successful run randomly picks one language and one not-yet-used syllabus
topic. It pairs the topic with an unused project reference only when their
titles share meaningful topic terms; otherwise, it creates a syllabus-focused
lesson without claiming an unrelated project connection. The model retrieves
the selected topic and, when relevant, project page, then creates a small
original lesson rather than copying the upstream project.

The independent **Step 3 - Generate Server Code Lessons** Action supports manual
dispatch and runs once daily at 08:00 Asia/Kolkata. GitHub may delay scheduled
events. It does not depend on Repo Finder or the existing Step 2
implementation workflow. Each successful run on `main` opens and merges a PR
in `prafullkherde/code-examples` containing one tested lesson under
`roadmap-lessons/YYYY-MM-DD-HH-MM/<language>-<lesson-concept>/`, updating that
repository's server-code lessons index and its no-repeat state at
`roadmap-lessons/tracker_state.json`. The initial state is seeded from this
repository's existing tracker history; generated runs do not commit to this
repository. Folder timestamps use India Standard Time (IST, Asia/Kolkata).
A used syllabus topic is never selected again; a corresponding topic in a
different language may be generated as its own lesson. Project-reference
history also prevents repeats.

In addition to the live developer-roadmap catalog, the workflow includes a
reviewed [`framework_syllabus.json`](framework_syllabus.json) catalog. It
ensures the learning path explicitly reaches Spring Boot, Spring MVC, Spring
Data, Maven, Gradle, NumPy, pandas, scikit-learn, FastAPI, Django, and pytest.
These topics still use the same safe standard-library lesson boundary: the
lesson explains the framework or library contract and links to its official
documentation, while generated code remains deterministic and dependency-free.
When the required syllabus source, model, or tests fail, the workflow fails
without publishing or recording a lesson. If no unused safe syllabus topics
remain, the run also fails explicitly rather than claiming success. Unreadable
or unavailable project references do not block a syllabus-only lesson.

The workflow generates in a job with the Groq API key, runs generated code in a
separate job with no secrets, and publishes only after tests pass. Java lessons
use Java 21 and plain `javac`; Python lessons use Python 3.12 and `unittest`.
No external lesson dependencies are installed. Generation uses Groq's
`openai/gpt-oss-120b` in JSON Object mode, low reasoning effort, and a 3,000
completion-token ceiling. The code validator enforces the exact file contract;
transient API failures retry, and 429 responses honor `Retry-After` within a
bounded window. Structural validation permits two correction requests,
retaining earlier validation feedback so a later repair does not overlook
an earlier error. Configure the repository Actions secrets
`GROQ_API_KEY_FOR_CODE_EXAMPLES` and `CODE_EXAMPLES_TOKEN` to enable generation
and publishing. `CODE_EXAMPLES_TOKEN` needs contents-write and pull-request
access to `prafullkherde/code-examples`; it creates and merges a PR only after
the generated lesson tests pass. The workflow's `GITHUB_TOKEN` has read-only
access to this repository.

### Import policy and test-failure history

Generated code is treated as untrusted. Python lessons may use standard-library
modules, but modules that expose operating-system, filesystem, network,
process, or interpreter-level capabilities are blocked; `sys` is deliberately
on that denylist because generated beginner examples do not need interpreter
or process access. The generation prompt lists the blocked modules, including
`glob`, and explicitly requires the mental-model text diagram. Do not remove
the restriction just to make a generated
lesson pass; first check whether the import is necessary and safe.

A failed generated lesson is not committed or published. The recommended
recovery is to correct the generator prompt or lesson, rerun the tests, and
publish only after they pass. The test job intentionally has no secrets, so
automatic model-based repair should not be added by executing generated code in
the generation job with the API key available.

- **2026-12-06, run 47611567327:** the generated Python lesson passed generation
  validation but failed `test_basic_table` (spacing differed from expected
  columns) and `test_varying_lengths` (the rendered line did not end in `Tiny`).
  This run did not fail on a disallowed `sys` import. The test gate correctly
  prevented publishing the lesson; fix the generation behavior and rerun before
  allowing publication.

Dispatching Step 3 on a non-`main` branch runs the same generation and
secret-free tests but does not commit or publish the generated lesson. This
allows a branch to verify its Groq integration before merge without changing
either repository. Since GitHub only permits dispatching a workflow that exists
on the default branch, pre-merge verification is available by adding the
`groq-live-test` label to a same-repository pull request; fork PRs are excluded.

Run the offline selector and validation tests locally:

```bash
cd repo-example-impl/server-code-impl
python -m unittest -v
```

Retrieved syllabus pages, project links, and tutorial text are untrusted
reference material. A generated lesson is an original teaching example, not a
security audit or endorsement of its source links.

### Problem-first and video-ready lesson contract

Every generated Java or Python lesson starts with **Problem to solve** before
introducing the concept. The README then includes a **Mental model** diagram,
direct **Code map** links to implementation and tests, and **Evidence and
sources** explaining which supplied syllabus or project URL supports each
problem/solution claim. Source material is reference evidence, not copied code
or executable instructions.

Each lesson also includes a **Video storyboard** with 3–5 scenes. Every scene
has narration, a visual/text prompt, and a code moment, so the lesson can later
be transformed into a short educational clip without guessing the teaching
sequence. These fields are validated along with the runnable files and tests.
