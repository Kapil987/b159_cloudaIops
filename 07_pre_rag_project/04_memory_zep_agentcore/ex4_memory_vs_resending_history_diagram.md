# ex4: Memory context vs resending the full history

Diagrams for `ex4_memory_vs_resending_history.py`.

## Problem we are solving

A support bot resends the entire chat transcript with every request. The prompt grows each visit, costs more, and eventually hits the model's context limit.
In this exercise you build a small loop: recall memory for the user, put it in front of the question, call a Groq model, then save the new Q/A. Alongside it you keep a raw `full_history.txt` that grows on every run, to compare sizes.
Done when: you run the script twice or more, and both printed character counts grow, with the full-history one growing faster.

## One run of the script

```mermaid
sequenceDiagram
    participant Main as __main__
    participant Mem as jsonfile_backend
    participant Hist as full_history.txt
    participant LLM as Groq model

    Main->>Mem: recall_memory(USER_ID, question)
    Mem-->>Main: memory text (size printed)
    Main->>Hist: append line, read whole file (size printed)
    Main->>Mem: chat_with_memory: recall again
    Main->>LLM: "What you remember about this user: ..." + question
    LLM-->>Main: answer
    Main->>Mem: save_memory(USER_ID, question, answer)
```

If memory is empty, the prompt is just the question. Otherwise the memory block is added in front, matching `general_chat` in the capstone.

## Two ways to carry the past

```mermaid
flowchart LR
    P["Past conversations"] --> A["Memory service: recalled context"]
    P --> B["Raw history file: whole transcript"]
    A --> S1["Prompt size: smaller"]
    B --> S2["Prompt size: grows without limit"]
    A --> K["Survives restarts via memory_data.json"]
```

Because memory goes to `jsonfile_backend`, it survives between the separate runs, unlike an in-process dict.
