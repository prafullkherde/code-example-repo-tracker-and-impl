# AI example coverage

This catalog defines the AI examples that belong in the destination
repository's **AI and other examples** collection. It covers AI-assisted
development across the SDLC, AI engineering literacy, and AI-driven
architecture without treating a generated lesson as proof of production
experience.

## What is already in place

The existing daily examples already demonstrate tool calling, vector search,
MCP validation, and multi-source MCP clients. The tracker also has bounded
Groq-backed generation, artifact validation, secret-free tests, pull-request
publishing, concurrency control, and no-repeat state.

## What this catalog adds

[`syllabus.json`](syllabus.json) makes the remaining interview-relevant areas
explicit: prompt and context engineering, agentic workflows, RAG grounding,
evals, guardrails, LLMOps, governance, human approval, observability, model
optimization, and secure delivery. Each lesson should use synthetic or
fixture-based data unless a separate capstone explicitly requires an external
service.

The catalog also covers the practical AI foundation beneath those patterns:
NumPy array reasoning, pandas preparation, scikit-learn pipelines, PyTorch
tensors and training boundaries, Transformer tokenization/inference, and
dataset lineage. Each entry carries official documentation links so the
problem and solution can be checked quickly from the generated lesson.

## Boundaries

These examples can demonstrate architecture and implementation literacy, but
they must not claim customer production deployments, model quality guarantees,
regulated-data compliance, or live cloud operations without separately
verified evidence. Do not add a fourth independent Groq workflow: the existing
Step 2, Step 3, and Step 4 jobs already share the `groq-lesson-generation`
concurrency group. AI examples should use the existing bounded generation and
PR-only publishing path, or be added manually through a reviewed PR.
