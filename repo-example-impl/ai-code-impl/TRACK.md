# AI lesson implementation track

This is the separate AI syllabus track. It publishes to
`prafullkherde/code-examples/ai-lessons/` and keeps AI examples independent
from UI and Java/Python server code lessons.

The existing catalog covers prompt/context engineering, LLM fundamentals,
agentic workflows, RAG, tool calling and MCP, evaluation, guardrails,
architecture, LLMOps, governance, human approval, observability, cost,
optimization, and secure delivery. Existing legacy examples must be assigned
stable `topic_id` metadata before they count toward coverage.

## Required lesson shape

Each lesson contains a deterministic implementation, focused tests, source
metadata, and a case study with:

- Problem
- Context
- Decision
- Implementation
- Validation
- Trade-offs
- Limitations

RAG and MCP are first-class topics. RAG lessons must show retrieval,
grounding, citations, and a failure case. MCP/tool lessons must show typed
contracts, permission checks, and structured results without unsafe side
effects.

## Safety boundary

Use synthetic or fixture-based data by default. Do not publish credentials,
private prompts, customer data, account identifiers, or claims of production
model quality. Live-provider or GPU capstones require a separate reviewed
project and secret-free validation before publication.
