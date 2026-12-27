# ex2: Swap the real model behind an alias

Diagrams for `ex2_swap_the_model.py`.

## Problem we are solving

A team wants the cheap classification alias to use a smaller model. If the model name is spread through the app code, that means edits in many files and a redeploy.
In this exercise you edit one line of `ALIAS_MAP` in `gateway.py` and leave the client call alone. The script prints the answer and `response.model`, the real model that answered.
Done when: before and after your edit, the printed model name changes but your calling code does not.

## What changes and what does not

Only the gateway's dict changes. The client keeps asking for `bedrock/planner_model`.

```mermaid
flowchart LR
    A["ex2 script: model = bedrock/planner_model"] --> G["gateway.py"]
    G --> M["ALIAS_MAP (the only thing you edit)"]
    M -->|before| R1["openai/gpt-oss-20b"]
    M -->|after| R2["llama-3.1-8b-instant"]
    R1 --> O["response.model shows the real name"]
    R2 --> O
    O --> A
```

`--reload` on uvicorn picks up the edit without a restart. `response.model` is how you confirm the swap took effect, since the request never named a real model.
