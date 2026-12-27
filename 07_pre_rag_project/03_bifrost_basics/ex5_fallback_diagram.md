# ex5: Fallback when the main model fails

Diagrams for `ex5_fallback.py`.

## Problem we are solving

A provider has a bad few minutes and the app returns errors to users, even though a second model could have answered.
In this exercise you ask for `bedrock/flaky_model`, which always fails, and pass `fallbacks=["bedrock/generation_model"]` through `extra_body`. Then you repeat the call with no fallbacks.
Done when: the first call returns an answer with `used_fallback` True, and the second call fails with a 502 instead of a made-up answer.

## Request with a fallback list

The SDK has no `fallbacks` argument, so it goes in `extra_body`. The gateway tries the primary, then each fallback in order.

```mermaid
sequenceDiagram
    participant App as ex5 script
    participant GW as gateway.py
    participant Backend as Groq

    App->>GW: model = flaky_model, extra_body fallbacks = [generation_model]
    GW->>Backend: "not-a-real-groq-model"
    Backend-->>GW: error
    GW->>Backend: "llama-3.1-8b-instant" (fallback)
    Backend-->>GW: answer
    GW-->>App: answer + gateway_fallback used_fallback True, alias_used generation_model
```

## With and without fallbacks

```mermaid
flowchart TB
    A["Primary alias fails"] --> B{"fallbacks list given?"}
    B -->|yes| C["try next alias"]
    C -->|succeeds| D["200, used_fallback True"]
    C -->|all fail| E["502 All attempts failed"]
    B -->|no| E
```

A successful fallback looks like a normal answer, so you have to read `gateway_fallback` in `model_extra` to know it happened.
