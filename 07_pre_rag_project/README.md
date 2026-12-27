# 05 — Observability, Evaluation, Authentication & Infra Basics

Eleven self-contained folders of hands-on practice exercises, each
teaching the SPECIFIC narrow skill a real capstone project —
[`38_rag_selfhosted_stack`](../../../38_rag_selfhosted_stack) — actually
needs. None of these are generic tool tutorials: every exercise mirrors
a real decision made in that project's code, and every folder's README
opens with **why the capstone uses this tool instead of the obvious
alternative** (nothing, a simpler DIY approach, or a different tool
entirely) and what trade-off that choice accepts.

Work through folders in this order — later ones lean lightly on
concepts from earlier ones (e.g. the ACL pattern first practiced in
`01_streamlit_basics`/`02_auth0_basics` reappears in `06_postgresql_basics`
and `07_qdrant_basics`), though each folder is fully runnable on its own.

| # | Folder | What it teaches | Needs |
|---|---|---|---|
| 01 | [`01_streamlit_basics`](01_streamlit_basics) | Session state across reruns, `st.query_params` for OAuth redirects, forms/file uploads/columns for a chat+upload+approvals UI | Nothing — fully local |
| 02 | [`02_auth0_basics`](02_auth0_basics) | Real OAuth2 login URL → code exchange → JWT claims → roles-to-principals, plus a real-Streamlit capstone combining this with folder 01 | A free Auth0 tenant |
| 03 | [`03_bifrost_basics`](03_bifrost_basics) | LLM gateway pattern: alias-based routing, swapping models via gateway config only, reading a cache/fallback field off a response, gateway-vs-provider errors | A free Groq key (mock gateway); optional real Bifrost via Docker |
| 04 | [`04_memory_zep_agentcore`](04_memory_zep_agentcore) | Deterministic vs. random memory keys, one interface behind two swappable backends | A free Groq key |
| 05 | [`05_langfuse_basics`](05_langfuse_basics) | Nested tracing spans across a multi-stage pipeline, scoring a past trace from a later request | Langfuse Cloud free tier (or local Docker Compose) + Groq key |
| 06 | [`06_postgresql_basics`](06_postgresql_basics) | `TEXT[]` ACL columns + `&&` overlap, generated `tsvector`+GIN full-text search, family/version-tracking rows | Docker (Postgres) |
| 07 | [`07_qdrant_basics`](07_qdrant_basics) | Vector CRUD, `FieldCondition`+`MatchAny` ACL filtering inside a vector search, payload indexing | Docker (Qdrant) |
| 08 | [`08_reranker_basics`](08_reranker_basics) | Two-stage retrieval (fast/approximate → slower/precise), optional-feature fallback design | Nothing — mocked reranker |
| 09 | [`09_ragas_basics`](09_ragas_basics) | RAGAS metrics, judge-LLM + embeddings wiring, golden dataset design | A free Groq key |
| 10 | [`10_bedrock_guardrails_basics`](10_bedrock_guardrails_basics) | Deterministic TP/TN/FP/FN evaluation of a real guardrail, input vs. output-side checks | Real AWS/Bedrock access (the one folder that needs this) |
| 11 | [`11_redis_queue_and_caching`](11_redis_queue_and_caching) | Streams+consumer-groups vs. a plain list queue, key+TTL caching, a Redis-shared rate limiter | Docker (Redis) |

## Setup (once, for all folders)

One `pyproject.toml` in this folder covers every subfolder. Run this a
single time from here (needs [uv](https://docs.astral.sh/uv/)):

```bash
cd 42_course_Sep/07_Observability_Evaluation_Authentication
uv sync
```

That creates one `.venv` here. After that, `uv run` works from inside any
subfolder (uv looks upward for the project), for example:

```bash
cd 03_bifrost_basics
uv run python ex1_call_through_gateway.py
```

Each folder still keeps its own `.env` (copy from its `.env.example`) and
its own `docker-compose.yml`. Python needs to be 3.11 or newer. If you
prefer pip: `python -m venv .venv`, activate it, then `pip install -e .`
from this folder.

## Shared conventions across every folder

- **`README.md`** — what the tool is, why the capstone uses it instead
  of the alternative, and the specific skills that folder's exercises
  build.
- **Numbered `.py` exercise files** — TODO-driven scripts (the
  scaffolding runs; the core logic is left for you to fill in), each
  ending in 2-3 short reflection questions that ask *why* a pattern
  exists and what breaks without it — not just "does your code run."
- **`SOLUTIONS.md`** — reference implementations plus the reasoning
  behind each answer, so you can self-check without an instructor.
- **`docker-compose.yml`** (where a real service is needed — folders
  03, 05, 06, 07, 11) — pinned to the **exact same image versions**
  `38_rag_selfhosted_stack/docker-compose.yml` uses, so what you
  practice here is byte-for-byte what you'll run in the capstone, not
  a "close enough" stand-in.

Each folder targets roughly 60–90 minutes of hands-on time.

## Where this leads

Once you've worked through all eleven folders, open
`38_rag_selfhosted_stack`'s real source side by side with what you
built — `app/auth.py`, `app/generation/llm.py`, `app/memory/`,
`app/observability.py`, `schema.sql`, `app/retrieval/vector_store.py`,
`app/retrieval/reranker.py`, `evals/run_ragas_eval.py`,
`evals/run_guardrails_eval.py`, and `app/storage/queue.py`/`cache.py`/
`app/retrieval/rate_limiter.py` should all read as "exactly what I
already practiced, wired into one real system."
