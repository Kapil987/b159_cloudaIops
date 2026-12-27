# ex3: Swap memory backends with one if/else

Diagrams for `ex3_swappable_backends.py`.

## Problem we are solving

A team may want Zep today and AgentCore tomorrow, and does not want every caller edited when that happens.
In this exercise you write `save_memory` and `recall_memory` as thin functions that pick `dict_backend` or `jsonfile_backend` from the `MEMORY_BACKEND` env var. Callers never know which one is active.
Done when: the same script runs with `MEMORY_BACKEND=dict` and `MEMORY_BACKEND=jsonfile`, and only the jsonfile run leaves `memory_data.json` on disk.

## Dispatch

Both backends have identical function signatures, which is what lets a plain if/else be enough.

```mermaid
flowchart TB
    C["__main__ calls save_memory / recall_memory"] --> D{"MEMORY_BACKEND == 'jsonfile'?"}
    D -->|yes| J["jsonfile_backend: reads and writes memory_data.json"]
    D -->|no, default dict| M["dict_backend: in-memory dict"]
```

## What survives a restart

```mermaid
flowchart LR
    R1["Run 1"] --> W["save one Q/A"]
    W -->|dict| X["lost when the process exits"]
    W -->|jsonfile| F["kept in memory_data.json"]
    F --> R2["Run 2 recalls it"]
    X --> R2b["Run 2 starts empty"]
```

With `dict`, a second run shows one Q/A again. With `jsonfile`, entries pile up across runs.
