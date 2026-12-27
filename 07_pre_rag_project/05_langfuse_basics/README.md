# 05 — Langfuse Basics

Warm-up exercises for the tracing pattern the `38_rag_selfhosted_stack`
capstone actually uses. Not a generic "tour of the Langfuse SDK" — every
exercise here mirrors a real decision made in that project's
`app/observability.py`.

## What Langfuse is

Langfuse is an LLM observability / tracing platform. You wrap a chunk of
work in a **span** (or observation), the SDK records its inputs, outputs,
timing, and any child spans nested inside it, and all of that shows up as
a searchable, filterable trace tree in a dashboard — one row per request,
expandable into every stage that request went through.

## Why not just use `print()` / `logging` instead

A single RAG request in the capstone project passes through five stages:
`rag_query` (root) → `guardrail_input` → `recall_memory` → `agent_invoke`
→ `guardrail_output`. Each stage calls an LLM, a memory service, or a
guardrail API, and each can independently be the reason an answer was
slow, wrong, or blocked.

With `print()`/`logging`, you get a flat stream of lines in a terminal or
a log file. To answer "why was request X slow" or "why did request X get
blocked", you'd grep timestamps and manually stitch lines back together
across possibly-interleaved concurrent requests — there's no structural
link between a log line and the specific request or stage it belongs to
unless you build that yourself (a request ID you thread through every
log call, a timestamp diff you compute by hand, etc.).

Langfuse gives you that structure for free: every span is automatically
nested under its parent, every trace is keyed by a `trace_id`, and the
dashboard renders the whole pipeline as a tree with per-stage timing and
inputs/outputs — click one request, see exactly which stage took long or
returned what. It also enables one pattern print/logging can't do at all
without a database of your own: attaching a **score** to a specific past
trace from a *separate, later* request (see exercise 3) — that's how the
capstone's thumbs-up/down feedback button links a rating back to the
exact trace that produced the answer being rated.

The tradeoff: tracing adds a network call (or at least a background
flush) per span, and a dependency on Langfuse being reachable. That's why
exercise 1's reflection questions ask you to think about when you'd
*disable* this on a hot path.

## Setup options

**Option A — Langfuse Cloud (recommended for this exercise, free tier):**
1. Sign up at https://cloud.langfuse.com (free tier is generous for
   learning/experimentation).
2. Create a project, then go to Settings → API Keys to get a public key
   and secret key.
3. Use `LANGFUSE_HOST="https://cloud.langfuse.com"` (US region) or the EU
   host shown in your project settings.

**Option B — self-hosted (what `38_rag_selfhosted_stack` actually runs):**
This folder's `docker-compose.yml` runs Langfuse's own stack (its own
dedicated Postgres + ClickHouse + Redis + MinIO, isolated from
`06_postgresql_basics`'s Postgres or anything else on your machine) at
the exact image versions `38_rag_selfhosted_stack/docker-compose.yml`
pins. More setup, not necessary just to learn the tracing API — skip
this unless you specifically want to see the self-hosted deployment
story:

```bash
cd 42_course_Sep/07_Observability_Evaluation_Authentication/05_langfuse_basics
docker compose up -d
```

Then open `http://localhost:3000`, sign up (any email/password — it's
local), create a project, and get your keys from Settings → API Keys,
same as Option A. Use `LANGFUSE_HOST="http://localhost:3000"` in
`.env`. Stop it when done: `docker compose down` (add `-v` to also
delete all data volumes).

Either way, the Python SDK code you write is identical — only the
`LANGFUSE_HOST`/`LANGFUSE_BASE_URL` value changes.

## Setup

```bash
cd 42_course_Sep/07_Observability_Evaluation_Authentication/05_langfuse_basics
cp .env.example .env
# edit .env: paste your Langfuse public/secret keys and a free Groq key
# (console.groq.com/keys)
uv sync
```

## Exercises

Work through these in order — each builds on the last.

1. **`01_first_traced_call.py`** — send one Groq LLM call wrapped in a
   single Langfuse span. Confirm it shows up in the dashboard.
2. **`02_nested_pipeline.py`** — a tiny 3-stage fake pipeline (clean
   input → call LLM → format output) as nested parent/child spans,
   using the `output_`-prefix convention to route fields into Langfuse's
   dedicated `output` field vs. generic `metadata`.
3. **`03_score_a_past_trace.py`** — capture a `trace_id` from one call,
   then in a separate, later call attach a score to it by ID alone —
   the exact shape of the capstone's "rate this past answer" feedback
   flow.
4. **`04_mini_rag_pipeline.py`** (capstone-shaped) — reproduce the
   capstone's actual 5-stage nesting (`rag_query` → `guardrail_input` →
   `recall_memory` → `agent_invoke` → `guardrail_output`) with simplified
   fake logic for every stage except one real Groq call, then score the
   resulting trace using the pattern from exercise 3.

Each file has TODOs — the surrounding code runs, but the tracing calls
are left for you to fill in. Check your work against `SOLUTIONS.md`.

## Time estimate

60-90 minutes total across all four exercises.
