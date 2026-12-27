"""
Exercise 5: multi-provider/multi-model fallback.

The README's "why a gateway" list mentions fallback alongside caching
and rate limiting as a cross-cutting feature the gateway can own
instead of your app code — this exercise is the one that actually
proves it.

Real Bifrost's fallback is a per-REQUEST field (confirmed against
Bifrost's docs), not something set once in config.json:

    {
      "model": "openai/gpt-4o-mini",
      "messages": [...],
      "fallbacks": ["anthropic/claude-3-5-sonnet-20241022", "bedrock/..."]
    }

gateway.py's mock reproduces exactly this shape: pass a `fallbacks`
list of aliases alongside your primary `model` alias, and the mock
tries them in order if the primary fails. `ALIAS_MAP` in gateway.py
already has a deliberately-broken alias for this exercise:
"bedrock/flaky_model" -> "not-a-real-groq-model" (a model name Groq
will reject) -- so the primary attempt always fails here, forcing a
real fallthrough.

Run gateway.py first (see README), then:
    uv run python ex5_fallback.py
"""
import os

from openai import OpenAI

client = OpenAI(api_key="not-needed", base_url="http://localhost:8080/v1")


def call_with_fallback(question: str) -> dict:
    """Call the mock gateway with model="bedrock/flaky_model" as the
    PRIMARY, and "bedrock/generation_model" as the fallback.

    TODO:
    1. Call client.chat.completions.create(...) — but the openai SDK
       doesn't know about a "fallbacks" field, so you can't pass it as
       a normal kwarg. Pass it via `extra_body={"fallbacks": [...]}`
       (the openai SDK's escape hatch for provider-specific fields the
       SDK's type signature doesn't know about — the exact same
       mechanism real Bifrost client code would use for this field).
    2. Return response.model_extra["extra_fields"]["gateway_fallback"]
       merged with the answer text, so main() can print both.
    """
    raise NotImplementedError


def main():
    result = call_with_fallback("What is the capital of Japan?")
    print(result)

    # TODO: also try calling with model="bedrock/flaky_model" and NO
    # fallbacks list at all. Confirm you get a real error back (502)
    # instead of a silent wrong answer -- a gateway with no configured
    # fallback still fails loudly, it doesn't invent a fallback for you.


if __name__ == "__main__":
    main()


# --- Reflection questions ---
# 1. The response for a successful fallback looks almost identical to
#    a successful primary call — same shape, same fields, just
#    different content. If your app code never checks
#    `gateway_fallback.used_fallback`, would you even notice you'd
#    silently been running on a fallback model for a week? What's the
#    cost of that model being cheaper/worse/different, invisibly?
# 2. This exercise's "failure" is a permanently broken alias — real
#    outages are usually temporary (a provider having a bad five
#    minutes). Does a fallback list help more with a permanent
#    misconfiguration or a transient outage? Which one does `ALIAS_MAP`
#    itself already handle without any fallback at all (hint: exercise
#    4)?
# 3. Fallback and caching are both "gateway config, not app code" per
#    this folder's README. What's a THIRD cross-cutting concern you can
#    imagine wanting to add at the gateway layer someday, that you'd
#    rather not scatter across every place in your app that calls an
#    LLM?
