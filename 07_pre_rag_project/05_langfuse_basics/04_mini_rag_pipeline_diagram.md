# 04: Mini RAG pipeline trace

Diagrams for `04_mini_rag_pipeline.py`.

## Problem we are solving

A question answering service runs safety checks, memory lookup, the LLM call and an output check. When a request is blocked or slow, you need to see which stage did it and whether the paid LLM call even ran.
In this exercise you trace the pipeline as one `rag_query` root span with four child spans, then attach a thumbs-up score to the finished trace by its ID.
Done when: the dashboard shows one `rag_query` trace with four nested child spans and a `user_feedback` score. A question containing "hack" shows `output_blocked=True` on `guardrail_input` and no `agent_invoke` span.

## Span tree and short-circuit

Only `agent_invoke` makes a real Groq call. The other stages are fake logic. If `guardrail_input` blocks the question, the function returns early.

```mermaid
flowchart TB
    Root["rag_query (root span)"] --> G1["guardrail_input"]
    G1 -->|"blocked"| Early["return refusal, skip the rest"]
    G1 -->|"safe"| M["recall_memory"]
    M --> A["agent_invoke (Groq call)"]
    A --> G2["guardrail_output"]
    G2 -->|"answer too short"| Refuse["final = can't share that answer"]
    G2 -->|"ok"| Keep["final = answer"]
```

Both outcomes still write `output_answer` on the root span. The early return skips the LLM call, so it costs nothing.

## Trace first, score later

```mermaid
sequenceDiagram
    participant Main as main block
    participant RQ as rag_query
    participant LF as Langfuse

    Main->>RQ: rag_query("user_123", question)
    RQ->>LF: root span and 4 child spans
    RQ-->>Main: answer and trace_id
    Main->>LF: tracer.score(trace_id, "user_feedback", 1.0)
    Main->>LF: flush
```

The score call reuses the pattern from exercise 3, it only needs the `trace_id`.
