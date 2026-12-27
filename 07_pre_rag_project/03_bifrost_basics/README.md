# 03 — Bifrost Basics (LLM Gateway)

Warm-up exercises for the gateway pattern the `38_rag_selfhosted_stack`
capstone actually uses. Not a generic "tour of Bifrost's UI" — every
exercise here mirrors a real decision made in that project's
`app/generation/llm.py` and `bifrost-data/config.json`.

## What Bifrost is

[Bifrost](https://github.com/maximhq/bifrost) is a self-hosted LLM
gateway: a service that sits between your application and one or more
real LLM providers (Bedrock, OpenAI, Anthropic, ...), exposing an
OpenAI-compatible `/v1/chat/completions` API. Your app talks to the
gateway using the plain `openai` Python SDK, pointed at the gateway's
`base_url` instead of `api.openai.com`. The model string your app sends
isn't a real provider model ID — it's an **alias** (e.g.
`"bedrock/generation_model"`) that the gateway's own config resolves to
whatever real model it's currently pointed at.

`38_rag_selfhosted_stack/app/generation/llm.py` does exactly this:

```python
_client = OpenAI(api_key=settings.BIFROST_API_KEY or "not-needed", base_url=settings.BIFROST_URL)
...
response = _client.chat.completions.create(model=model, ...)  # model="bedrock/generation_model"
```

and `bifrost-data/config.json` maps that alias to a real Bedrock model
ID under `providers.bedrock.keys[].aliases`.

## Why this project uses a gateway instead of calling Bedrock/OpenAI directly

Without a gateway, `app/generation/llm.py` would import a
provider-specific SDK (`boto3`'s Bedrock Runtime client, say) and
hardcode a real model ID. Switching providers, switching models, adding
a fallback, or adding caching would all mean editing that application
code and redeploying the `api` container.

With Bifrost in front:
- **App code stays on the standard OpenAI SDK/API shape**, no matter
  which real provider is behind the alias. Swapping the alias's target
  model is a one-line edit to `bifrost-data/config.json` — zero
  application code changes, zero redeploy of the `api`/`worker`
  containers (see exercise 2).
- **Cross-cutting features become gateway config, not app code.**
  `38_`'s Bifrost runs a Redis-backed `semantic_cache` plugin — caching
  is entirely the gateway's job; `app/generation/llm.py` only *reads*
  the result via a non-standard `cache_debug` field (exercise 3). Rate
  limiting, multi-provider fallback, and centralized API-key management
  work the same way: configured once at the gateway, invisible to every
  caller.
- **The alternative ("nothing" — call providers directly)** is fine
  for a single provider and a single model, forever. It stops being
  fine the moment you want to compare Bedrock vs. OpenAI, run staging
  on a cheap model and production on an expensive one, or add caching
  without touching five different call sites that each learned to call
  a provider's SDK slightly differently.

**Trade-off**: the gateway is now a dependency your app can't function
without — an extra network hop, an extra thing that can be down, and an
extra place an error can originate from (see exercise 4's "gateway
error vs. provider error" distinction).

## Why this folder mocks Bifrost instead of running it in Docker

`38_rag_selfhosted_stack` runs real Bifrost via Docker Compose against
real AWS Bedrock credentials — appropriate for the capstone, but a lot
of infrastructure for a first pass at the *concept*. `gateway.py` in
this folder is a ~90-line FastAPI app that reproduces just the three
things that matter for these exercises: an alias-to-model map, an
OpenAI-compatible `/v1/chat/completions` route, and a hash-based cache
with a `cache_debug` field on hits — calling a free-tier Groq model as
its real backend instead of Bedrock. The `openai` SDK calls you write
against it are byte-for-byte what you'd write against real Bifrost;
only `base_url` and what's running behind it differ. Once this clicks,
`38_`'s `docker-compose.yml` `bifrost:` service and
`bifrost-data/config.json` should read as "the same thing, for real."

## Skills these exercises build

- Pointing the standard `openai` SDK at a custom `base_url` and calling
  it exactly like you'd call a real provider
- Understanding that a "model" string sent to a gateway can be an
  arbitrary alias, resolved entirely on the gateway side
- Changing a gateway's alias-to-model mapping and confirming calling
  code needs zero changes
- Reading a non-standard field off an OpenAI SDK response via
  `response.model_extra` (how Bifrost's `cache_debug` block surfaces)
- Recognizing the difference between a gateway-side error (bad alias)
  and a provider-side error

## Setup

```bash
cd 42_course_Sep/07_Observability_Evaluation_Authentication/03_bifrost_basics
cp .env.example .env
# edit .env and paste in a free Groq key (console.groq.com/keys)
uv sync
```

Start the mock gateway in its own terminal and leave it running for all
five exercises:

```bash
uv run uvicorn gateway:app --port 8080 --reload
```

## Exercises

Work through these in order — each builds on the last. Keep
`gateway.py` running throughout.

1. **`ex1_call_through_gateway.py`** — call the gateway via the `openai`
   SDK, requesting a model by alias. Confirm your code needs zero
   knowledge of which real provider/model actually answers.
2. **`ex2_swap_the_model.py`** — edit `gateway.py`'s `ALIAS_MAP` only
   (a stand-in for editing `bifrost-data/config.json`), and confirm the
   calling code is untouched yet a different real model answers.
3. **`ex3_read_cache_debug.py`** — call the same question twice and read
   the gateway's `cache_debug` field off `response.model_extra`, the
   exact pattern `app/generation/llm.py` uses to detect a cache hit.
4. **`ex4_break_it_unknown_alias.py`** — request an alias the gateway
   doesn't know, and see where and how that error surfaces compared to
   a working call.
5. **`ex5_fallback.py`** — still against `gateway.py` (keep it
   running). Pass a `fallbacks` list alongside a deliberately-broken
   primary alias, and confirm the request still succeeds by falling
   through to a working one — the same per-request `fallbacks` field
   real Bifrost exposes.

Each file has TODOs — the surrounding code runs, but the SDK calls and
response-reading logic are left for you to fill in. Check your work
against `SOLUTIONS.md`.

## Optional: run real Bifrost via Docker Compose

Exercises 1-5 all use `gateway.py` (a mock, no Docker needed) so the
*concepts* are cheap to practice. This repo also includes a
`docker-compose.yml` running the **actual** `maximhq/bifrost:v1.6.9`
image — the exact version `38_rag_selfhosted_stack/docker-compose.yml`
pins — so you can look at Bifrost's real config format and UI before
meeting it again in the capstone. Not required for any exercise above;
purely optional exploration. Mapped to host port `8081` (not `8080`,
which `gateway.py` uses) so you can run both side by side if you want
to compare them directly.

```bash
docker compose up -d
```

Bifrost's UI/API both live at `http://localhost:8081`. On first run,
create `./bifrost-data/config.json` with a Groq provider (Bifrost
supports Groq as an OpenAI-compatible provider) and an alias, e.g.:

```json
{
  "providers": {
    "groq": {
      "keys": [
        {
          "name": "groq-key",
          "models": ["*"],
          "weight": 1.0,
          "openai_key_config": { "api_key": "your-groq-api-key" }
        }
      ]
    }
  }
}
```

then use aliases in the form `groq/llama-3.1-8b-instant` (no alias
indirection needed for this exercise — you can call a real Groq model
name directly through Bifrost, or add your own alias in the UI, your
choice). Stop it when done: `docker compose down`.

## Time estimate

60-90 minutes total across all five exercises (exercise 5 adds ~15-20
minutes for the Docker Compose setup).
