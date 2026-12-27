"""
Exercise 4 — break it: ask for an alias the gateway doesn't know.

Scenario: someone on your team typos a model setting — they mean to
request "bedrock/generation_model" but write "bedrock/generaton_model"
(missing an "i"). This exercise is about noticing WHERE that failure
surfaces, and what the error looks like, compared to a provider-side
error (e.g. a bad API key, or a real model name the provider itself
doesn't recognize).

Run (with gateway.py running in another terminal):
    uv run python ex4_break_it_unknown_alias.py
"""
from openai import APIStatusError, OpenAI

GATEWAY_URL = "http://localhost:8080/v1"


def try_alias(client: OpenAI, alias: str) -> None:
    print(f"\n--- Requesting model={alias!r} ---")
    try:
        response = client.chat.completions.create(
            model=alias,
            max_tokens=30,
            messages=[{"role": "user", "content": "Say hi."}],
        )
        print(f"Success. Answered by: {response.model}")
    except APIStatusError as e:
        # TODO: print e.status_code and e.message (or e.response.json())
        # so you can see exactly what the gateway sent back. Compare
        # gateway.py's error body (in the /v1/chat/completions handler,
        # the `if real_model is None` branch) with what you're printing.
        raise NotImplementedError


if __name__ == "__main__":
    client = OpenAI(api_key="not-needed", base_url=GATEWAY_URL)

    # A real, working alias — should succeed.
    try_alias(client, "bedrock/generation_model")

    # A typo'd alias that doesn't exist in gateway.py's ALIAS_MAP —
    # should fail, but WHERE does it fail?
    try_alias(client, "bedrock/generaton_model")


# --- Reflection ---------------------------------------------------------
# 1. The typo'd alias fails at the GATEWAY, before any real
#    provider/backend is ever called. If instead your app called the
#    real provider directly with a bad/misspelled model name, would the
#    error look any different, or come from anywhere different? Is that
#    a meaningful distinction, or does it not actually matter to
#    whoever's debugging the 500?
# 2. gateway.py's ALIAS_MAP is a plain Python dict with a handful of
#    entries. Bifrost's real config.json is the single source of truth
#    for every alias across the whole `38_rag_selfhosted_stack` project
#    (planner_model, generation_model, embeddings_model, and more as the
#    project grows). What operational risk does a gateway with dozens of
#    aliases across multiple teams introduce that a 3-entry dict here
#    doesn't make obvious?
# 3. This mock gateway has no authentication check at all — any client
#    that can reach port 8080 can use it. What's the actual cost of that
#    convenience? (Note: real Bifrost supports API-key auth — this
#    mock intentionally skips it to keep the exercise focused.)
