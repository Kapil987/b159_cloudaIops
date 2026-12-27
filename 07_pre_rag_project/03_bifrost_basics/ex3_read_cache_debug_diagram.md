# ex3: Read the gateway's cache_debug field

Diagrams for `ex3_read_cache_debug.py`.

## Problem we are solving

An app pays for the same question over and over, and nobody can tell whether an answer came from the cache or from a fresh model call.
In this exercise you send the same question twice and read `extra_fields.cache_debug` from `response.model_extra`, a field the gateway adds that is not in the official OpenAI schema.
Done when: call 1 shows `cache_hit` False and call 2 shows `cache_hit` True.

## Two identical calls

The gateway hashes `(alias, messages)`. The first call is a miss and gets stored. The second finds the same hash within 5 minutes.

```mermaid
sequenceDiagram
    participant App as ex3 script
    participant GW as gateway.py
    participant Backend as Real model

    App->>GW: question (call 1)
    GW->>GW: hash of alias + messages, not in cache
    GW->>Backend: call model
    Backend-->>GW: answer
    GW->>GW: store in cache
    GW-->>App: answer + cache_hit False

    App->>GW: same question (call 2)
    GW->>GW: same hash found, under 300 seconds old
    GW-->>App: stored answer + cache_hit True, hit_type direct
```

## Reading the extra field

```mermaid
flowchart LR
    R["response"] --> E["response.model_extra"]
    E -->|".get('extra_fields', {})"| X["extra_fields"]
    X -->|".get('cache_debug')"| C["cache_debug dict"]
    E -.->|missing key| N["None, no crash"]
```

The SDK keeps unknown JSON keys in `model_extra`. Using `.get()` at each step means a gateway with no cache plugin gives `None` instead of an error.
