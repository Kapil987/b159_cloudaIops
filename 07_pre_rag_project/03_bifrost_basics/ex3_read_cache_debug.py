"""
Exercise 3 — read a gateway-only field off the response via model_extra.

Scenario: `gateway.py` has its own hash-based cache (a simplified stand-
in for Bifrost's real `semantic_cache` plugin, run in "direct-only/hash"
mode in `38_rag_selfhosted_stack`). On a cache hit, it stuffs an
`extra_fields.cache_debug` block into the JSON response — a field that
does NOT exist in OpenAI's official response schema. The real
`app/generation/llm.py` reads exactly this shape:

    cache_debug = (response.model_extra or {}).get("extra_fields", {}).get("cache_debug")

`response.model_extra` works because the `openai` SDK's response models
are Pydantic models with `extra="allow"` — any JSON key the server sends
that ISN'T part of the official schema lands in `.model_extra` instead
of being dropped or raising a validation error.

Run (with gateway.py running in another terminal):
    uv run python ex3_read_cache_debug.py
"""
from openai import OpenAI

GATEWAY_URL = "http://localhost:8080/v1"
ALIAS = "bedrock/generation_model"


def ask_and_report_cache_status(question: str) -> str:
    client = OpenAI(api_key="not-needed", base_url=GATEWAY_URL)

    response = client.chat.completions.create(
        model=ALIAS,
        max_tokens=60,
        messages=[{"role": "user", "content": question}],
    )

    # TODO: read response.model_extra (a dict, or None if empty) and
    # pull out ["extra_fields"]["cache_debug"] the same way
    # app/generation/llm.py does — use .get() at each step so a missing
    # key doesn't crash. Print whatever cache_debug you find (or a
    # message saying it's missing).
    cache_debug = None  # TODO

    print(f"cache_debug: {cache_debug}")
    return response.choices[0].message.content


if __name__ == "__main__":
    question = "Name one benefit of caching, in five words or fewer."

    print("--- Call 1 (first time asking this exact question) ---")
    ask_and_report_cache_status(question)

    print("\n--- Call 2 (same exact question again) ---")
    ask_and_report_cache_status(question)

    print(
        "\nCall 1 should show cache_hit=False (nothing to reuse yet); "
        "call 2 should show cache_hit=True (gateway.py's _cache dict "
        "already had this exact question+alias pair hashed and stored)."
    )


# --- Reflection ---------------------------------------------------------
# 1. cache_debug lives under response.model_extra, not as a normal typed
#    field like response.choices or response.usage. What does that tell
#    you about the difference between "part of the OpenAI API contract"
#    and "a gateway vendor's own bonus data bolted onto that contract"?
# 2. gateway.py's cache is an EXACT-match hash — change even one
#    character of `question` and it's a guaranteed miss. What's the
#    tradeoff of that vs. a semantic cache (matching on MEANING, via
#    embeddings) that could hit on "What's a benefit of caching?" too?
#    Which one would you rather run in production, and why might you
#    pick the "worse-sounding" one anyway?
# 3. If gateway.py's cache plugin were disabled entirely, what would
#    happen when this script tries to read cache_debug? Trace through
#    the .get() chain in your TODO above and confirm it wouldn't crash —
#    why does that defensive-.get() pattern matter for a field that only
#    sometimes exists?
