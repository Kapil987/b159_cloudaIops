# Solutions — Bifrost Basics

## ex1_call_through_gateway.py

```python
def ask_through_gateway(question: str) -> str:
    client = OpenAI(api_key="not-needed", base_url=GATEWAY_URL)

    response = client.chat.completions.create(
        model=ALIAS,
        max_tokens=100,
        messages=[{"role": "user", "content": question}],
    )
    return response.choices[0].message.content
```

Nothing in this file names Groq, Bedrock, or any real model — `ALIAS`
is the only "model" concept this script knows about. Check
`gateway.py`'s `ALIAS_MAP` to see `"bedrock/generation_model"` currently
resolves to `"llama-3.1-8b-instant"` on Groq.

## ex2_swap_the_model.py

```python
def ask_and_report_model(question: str) -> None:
    client = OpenAI(api_key="not-needed", base_url=GATEWAY_URL)

    response = client.chat.completions.create(
        model=ALIAS,
        max_tokens=100,
        messages=[{"role": "user", "content": question}],
    )

    print(f"Answer: {response.choices[0].message.content}")
    print(f"Actually answered by: {response.model}")
```

Editing `ALIAS_MAP["bedrock/planner_model"]` in `gateway.py` from one
Groq model name to another and re-running this script (unchanged)
should show a different value in `response.model`, with zero edits to
`ex2_swap_the_model.py` itself. In the real project, the equivalent
edit is to `bifrost-data/config.json`'s
`providers.bedrock.keys[].aliases` — `app/generation/llm.py` is never
touched.

## ex3_read_cache_debug.py

```python
def ask_and_report_cache_status(question: str) -> str:
    client = OpenAI(api_key="not-needed", base_url=GATEWAY_URL)

    response = client.chat.completions.create(
        model=ALIAS,
        max_tokens=60,
        messages=[{"role": "user", "content": question}],
    )

    cache_debug = (response.model_extra or {}).get("extra_fields", {}).get("cache_debug")
    print(f"cache_debug: {cache_debug}")
    return response.choices[0].message.content
```

Call 1 prints `{'cache_hit': False, 'hit_type': None}` (nothing to
reuse yet); call 2, with the identical question, prints
`{'cache_hit': True, 'hit_type': 'direct'}` — `gateway.py` found the
same hashed `(alias, messages)` key still within `CACHE_TTL_SECONDS` and
returned the stored response instead of calling Groq again.

## ex4_break_it_unknown_alias.py

```python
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
        print(f"status_code={e.status_code}")
        print(f"message={e.message}")
```

The working alias succeeds normally. The typo'd alias
(`"bedrock/generaton_model"`) gets a `404` straight back from
`gateway.py`'s own `if real_model is None` branch — Groq is never
called at all. The error message
(`"Unknown model alias 'bedrock/generaton_model' — add it to ALIAS_MAP..."`)
is Bifrost-shaped (a gateway-side rejection), not Groq-shaped (which
would instead complain about an unrecognized *real* model name, if you
passed one directly to Groq).

## ex5_fallback.py

```python
def call_with_fallback(question: str) -> dict:
    response = client.chat.completions.create(
        model="bedrock/flaky_model",
        max_tokens=60,
        messages=[{"role": "user", "content": question}],
        extra_body={"fallbacks": ["bedrock/generation_model"]},
    )
    return {
        "answer": response.choices[0].message.content,
        "gateway_fallback": response.model_extra["extra_fields"]["gateway_fallback"],
    }
```

`bedrock/flaky_model` always fails (its alias resolves to a made-up
Groq model name), so the primary attempt in `gateway.py`'s
`attempts = [alias] + list(fallbacks)` loop always raises, and the
loop moves on to `"bedrock/generation_model"`, which succeeds. Printed
result shows `gateway_fallback: {'used_fallback': True, 'alias_used':
'bedrock/generation_model'}` — same answer shape you'd get from a
normal successful call, distinguishable only by that field.

Calling with `model="bedrock/flaky_model"` and no `fallbacks` at all
(or an empty list) makes `attempts = ["bedrock/flaky_model"]` — the
only attempt fails, the `for/else` falls through, and you get a real
`502` with `"All attempts failed. Last error: ..."` — no silent
wrong answer, no invented fallback.
