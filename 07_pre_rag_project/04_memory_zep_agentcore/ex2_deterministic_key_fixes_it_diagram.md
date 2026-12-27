# ex2: A deterministic key fixes memory

Diagrams for `ex2_deterministic_key_fixes_it.py`.

## Problem we are solving

In exercise 1 memory was saved but never found, because the storage key changed on every call.
In this exercise you make `_get_key_for` a pure function of the user: `"user-" + sha256(user_id)[:24]`. Alice and Bob each get their own bucket.
Done when: Alice recalls both of her Q/A pairs, Bob sees only his own, the key for Alice is equal on two calls, and `_store` has 2 keys.

## Same user, same bucket

```mermaid
flowchart TB
    A["user_id: auth0|alice-111"] --> H["sha256, first 24 hex chars, prefix user-"]
    H --> KA["key A"]
    B["user_id: auth0|bob-222"] --> H2["same function"]
    H2 --> KB["key B"]
    KA --> SA["_store[key A] = 2 Q/A entries"]
    KB --> SB["_store[key B] = 1 Q/A entry"]
```

Both `save_memory` and `recall_memory` compute the key from `user_id`, so they land in the same bucket. Different users hash to different keys, so nothing leaks between them.

## Recall output

```mermaid
flowchart LR
    L["_store[key]: list of Q/A strings"] --> J["joined with newline, ---, newline"]
    J --> R["returned as one string"]
```

An unknown user gets an empty list, so `recall_memory` returns an empty string.
