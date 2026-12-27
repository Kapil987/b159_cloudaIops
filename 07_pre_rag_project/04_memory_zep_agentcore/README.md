# 04 — Memory: Zep vs. AgentCore (the toggle pattern)

Warm-up exercises for the memory pattern the `38_rag_selfhosted_stack`
capstone actually uses. Not a generic "conversation memory tutorial" —
every exercise here mirrors a real decision made in that project's
`app/memory/zep_backend.py`, `app/memory/agentcore_backend.py`, and the
dispatcher in `app/memory/__init__.py`.

## What this is

`38_rag_selfhosted_stack` gives an LLM chatbot memory of past
conversations with a given user, toggleable between two very
differently-shaped backends behind one identical interface:

```python
def recall_memory(user_id: str, query: str) -> str: ...
def save_memory(user_id: str, question: str, answer: str) -> None: ...
```

**Zep**: one stable per-user "thread" — a sha256 hash of the user id
used as a deterministic `thread_id` — feeding a temporal knowledge graph
that accumulates facts/entities across *every* thread that user has ever
had. **AgentCore**: a `(actor_id, session_id)` namespace tuple (both set
to the same sanitized user id) storing LangChain `HumanMessage`/
`AIMessage` objects; AWS extracts facts/summaries asynchronously in the
background — no graph, no relationships between facts. Wildly different
internals, identical two-function interface, chosen by one setting:

```python
# app/memory/__init__.py
def recall_memory(user_id: str, query: str) -> str:
    if settings.MEMORY_BACKEND == "agentcore":
        return agentcore_backend.recall_memory(user_id, query)
    return zep_backend.recall_memory(user_id, query)
```

## Why bother with a memory service instead of a plain dict, or nothing at all

**Why not just re-send the entire chat history every time?** Because
every provider bills by input tokens and enforces a hard context-window
ceiling — a raw transcript grows without bound across a long-running
relationship with a user, while a *memory* service (real or toy) is
built to compress/summarize/extract instead of accumulate verbatim.
Exercise 4 puts an actual character count on this gap, growing across
repeated runs, so it's a number you've seen instead of a claim you've
read.

**Why not a plain Python dict in the API process?** Two reasons, both
of which exercises 1-2 make concrete before exercise 3 even gets there:
- A dict keyed the WRONG way (randomly, per call) never actually
  persists anything, even within a single process — exercise 1 makes
  this failure visible in about 15 lines of code.
- Even a *correctly*-keyed in-process dict dies the moment the process
  restarts, and doesn't exist on a second replica behind a load
  balancer. `38_`'s real API runs as a container that gets redeployed
  and could run multiple replicas — memory needs to live somewhere that
  outlives and is shared across process instances, which is exactly what
  Zep (a hosted service) and AgentCore (an AWS-managed store) are.

**Trade-off**: an external memory service is another network call per
turn, another thing that can be slow or down (both real backends fail
silently rather than block the answer — see `zep_backend.py`'s
`try/except: return ""`), and — same as any cache — a source of subtly
*stale* data if you're not careful about what you use it for (see
`generate_answer()` in `llm.py`, which deliberately takes NO memory
context at all, for exactly this reason).

## Skills these exercises build

- Recognizing why a memory/cache key must be a deterministic function of
  the user, not something random per call — and what breaks when it
  isn't
- Designing one narrow interface (`recall_memory`/`save_memory`) that
  two structurally different backends can sit behind
- The "one if/else on a setting" dispatch pattern — no factory function,
  no class hierarchy — this project uses for every backend toggle
  (memory, reranking)
- Reasoning concretely about why raw history resending doesn't scale,
  instead of just accepting "it doesn't" as received wisdom

## Setup

```bash
cd 42_course_Sep/07_Observability_Evaluation_Authentication/04_memory_zep_agentcore
cp .env.example .env
# edit .env: paste a free Groq key (console.groq.com/keys) for exercise 4
uv sync
```

No real Zep or AgentCore account needed — every exercise here uses toy
backends (a plain dict, a JSON file on disk) that mirror the SHAPE of
the real ones, not their actual internals.

## Exercises

Work through these in order — each builds on the last.

1. **`ex1_random_key_never_persists.py`** — a recall/save pair keyed by
   a brand-new random id on every call. Run it and watch memory fail to
   persist even within the same process, seconds after saving.
2. **`ex2_deterministic_key_fixes_it.py`** — the same interface, fixed
   with a deterministic per-user key (a sha256 hash of `user_id`,
   exactly like `zep_backend.py`'s `_thread_id_for`).
3. **`ex3_swappable_backends.py`** — dispatch between `dict_backend.py`
   (given complete) and `jsonfile_backend.py` (you implement) via a
   single `if/else` on a `MEMORY_BACKEND` setting — the exact toggle
   shape `app/memory/__init__.py` uses for real.
4. **`ex4_memory_vs_resending_history.py`** — wire `jsonfile_backend.py`
   into a real Groq call the way `general_chat()` does, and compare the
   memory-context size against a naive "resend the whole raw transcript"
   alternative across repeated runs.

Each file has TODOs — the surrounding code runs, but the key-derivation,
storage, and dispatch logic are left for you to fill in. Check your work
against `SOLUTIONS.md`.

## Time estimate

60-90 minutes total across all four exercises.
