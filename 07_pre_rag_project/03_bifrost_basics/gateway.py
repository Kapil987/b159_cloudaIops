"""
gateway.py — a tiny stand-in for Bifrost. Given to you complete, not a
TODO: this is infrastructure you call, not code you write yourself.

Why a mock instead of real Bifrost: this exercise is about the CONCEPT
Bifrost embodies — app code talks to a stable alias over a standard
OpenAI-shaped API, and a gateway-side config maps that alias to a real
provider model — not about learning Bifrost's own Docker/UI mechanics.
`38_rag_selfhosted_stack` runs real Bifrost in Docker Compose (see its
`bifrost-data/config.json` and `docker-compose.yml`'s `bifrost:`
service) once you get there; this file reproduces just enough of its
shape — an alias map + an OpenAI-compatible /v1/chat/completions route
+ a hash-based cache — to practice the pattern without a container.

Run this first, in its own terminal, and leave it running:
    uv run uvicorn gateway:app --port 8080 --reload

--reload means editing ALIAS_MAP below (exercise 2) and saving takes
effect immediately, no manual restart needed.
"""
import hashlib
import json
import os
import time

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from openai import OpenAI

load_dotenv()

app = FastAPI(title="mock-bifrost-gateway")

# The real backend this mock gateway calls on your behalf. Bifrost's own
# Bedrock provider config uses AWS credentials; we use Groq's
# OpenAI-compatible endpoint instead so no cloud account is needed for
# this exercise (see README for why).
_backend = OpenAI(api_key=os.environ["GROQ_API_KEY"], base_url="https://api.groq.com/openai/v1")

# --- This dict is the gateway's own config — the exact equivalent of
# Bifrost's bifrost-data/config.json's providers.bedrock.keys[].aliases.
# Client code (the exercises in this folder) NEVER sees or names a real
# model — it only ever asks for an alias like "bedrock/generation_model".
# Exercise 2 has you edit ONLY this dict.
ALIAS_MAP = {
    "bedrock/generation_model": "llama-3.1-8b-instant",
    "bedrock/planner_model": "openai/gpt-oss-20b",
    # Deliberately broken alias for exercise 5's fallback test — points
    # at a model Groq doesn't serve, so the "primary" always fails and
    # the request has to actually fall through to the fallback to
    # succeed. Real Bifrost's fallback would normally trigger on a
    # provider outage, not a bad model id — this is just the simplest
    # way to force a failure on demand without needing two real
    # providers.
    "bedrock/flaky_model": "not-a-real-groq-model",
}

# --- A "direct-only" (hash) cache — the same mode 38_'s real Bifrost
# config uses for its semantic_cache plugin (see that project's git
# history: "Enable Bifrost's semantic_cache plugin in direct-only (hash)
# mode"). It's an EXACT-match cache keyed by a hash of (alias, messages)
# — no embeddings, no similarity search, just "have I seen this exact
# request before." Entries expire after CACHE_TTL_SECONDS, mirroring
# config.json's "ttl": "5m".
CACHE_TTL_SECONDS = 300
_cache: dict[str, tuple[float, dict]] = {}


def _cache_key(alias: str, messages: list[dict]) -> str:
    raw = json.dumps({"alias": alias, "messages": messages}, sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()


def _resolve_and_call(alias: str, messages: list[dict], max_tokens: int) -> dict:
    """Resolves one alias and calls the real backend — raises if the
    alias is unknown OR if the backend call itself fails (e.g. exercise
    5's deliberately-broken "flaky_model" alias). Callers below decide
    what to do with that failure — the chatbot's job is only to route
    for one attempt.
    """
    real_model = ALIAS_MAP.get(alias)
    if real_model is None:
        raise ValueError(f"Unknown model alias '{alias}' — add it to ALIAS_MAP in gateway.py first.")
    completion = _backend.chat.completions.create(model=real_model, max_tokens=max_tokens, messages=messages)
    return completion.model_dump()


@app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    body = await request.json()
    alias = body.get("model", "")
    messages = body.get("messages", [])
    max_tokens = body.get("max_tokens", 256)
    # Real Bifrost's fallback feature is a per-REQUEST field, not
    # something configured once in config.json — you pass a list of
    # "provider/model" strings alongside your primary `model`, and
    # Bifrost tries them in order if the primary fails. Same shape
    # here: an optional "fallbacks" list of aliases, tried in order
    # after the primary. See exercise 5.
    fallbacks = body.get("fallbacks", [])

    key = _cache_key(alias, messages)
    cached = _cache.get(key)
    if cached is not None:
        cached_at, response = cached
        if time.time() - cached_at < CACHE_TTL_SECONDS:
            response = dict(response)
            response["extra_fields"] = {"cache_debug": {"cache_hit": True, "hit_type": "direct"}}
            return response
        del _cache[key]  # expired

    attempts = [alias] + list(fallbacks)
    last_error = None
    for attempt_alias in attempts:
        try:
            response = _resolve_and_call(attempt_alias, messages, max_tokens)
            break
        except Exception as e:
            last_error = e
            continue
    else:
        # Every attempt (primary + all fallbacks) failed — this is the
        # ONLY case that reaches the client as an error. A fallback
        # that succeeds is invisible to the caller except for the
        # extra_fields.gateway_fallback field below.
        return JSONResponse(
            status_code=502,
            content={"error": {"message": f"All attempts failed. Last error: {last_error}"}},
        )

    _cache[key] = (time.time(), response)

    response = dict(response)
    used_fallback = attempt_alias != alias
    response["extra_fields"] = {
        "cache_debug": {"cache_hit": False, "hit_type": None},
        # Not a real Bifrost field — added here so exercise 5 can SEE
        # whether a fallback fired, since a successful fallback
        # otherwise looks identical to a successful primary call.
        "gateway_fallback": {"used_fallback": used_fallback, "alias_used": attempt_alias},
    }
    return response
