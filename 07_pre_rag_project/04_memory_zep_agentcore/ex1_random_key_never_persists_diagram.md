# ex1: Random memory key never persists

Diagrams for `ex1_random_key_never_persists.py`.

## Problem we are solving

A chatbot is meant to remember what a user said, but every time the user comes back it acts like they are new, even within the same minute.
In this exercise you write `_get_key_for` the wrong way on purpose: it returns a new `uuid4` on every call and ignores `user_id`. You run it to see where the failure shows up.
Done when: `recall_memory` returns an empty string right after `save_memory` for the same user, and `_store` has one key per call.

## Why recall finds nothing

`save_memory` and `recall_memory` each call `_get_key_for`, so each gets a different random key.

```mermaid
sequenceDiagram
    participant Main as __main__
    participant Save as save_memory
    participant Recall as recall_memory
    participant Store as _store dict

    Main->>Save: user_id, question, answer
    Save->>Save: key = uuid4 (say K1)
    Save->>Store: append Q/A under K1
    Main->>Recall: same user_id
    Recall->>Recall: key = uuid4 (say K2, new)
    Recall->>Store: get K2
    Store-->>Recall: nothing
    Recall-->>Main: empty string
```

The data was saved, but under a key nobody will ever ask for again. Nothing crashes, memory just silently does not work.
