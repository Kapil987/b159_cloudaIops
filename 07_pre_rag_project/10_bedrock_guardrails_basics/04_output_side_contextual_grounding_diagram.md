# 04: Output gate with contextual grounding

Diagrams for `04_output_side_contextual_grounding.py`.

## Problem we are solving

A leave-policy chatbot retrieves a document that says 12 days of annual leave. The LLM answers "30 days plus 5 personal days". The input check can not catch this, because the question was fine. The employee plans a holiday on a wrong number.
In this exercise you send the question, the retrieved context and the answer to `apply_guardrail` with `source="OUTPUT"`, tagging the context as `grounding_source` and the question as `query`. You then read the grounding and relevance scores for a correct answer and a made-up one.
Done when: the grounded answer passes with `NONE`, and the hallucinated one is flagged if Contextual Grounding Check is enabled. If it is not enabled you see `NONE` for both and no `contextualGroundingPolicy`, which means the check never ran.

## What gets sent

```mermaid
flowchart TB
    CH["context_chunks"] --> J["Join with blank lines"]
    J --> B1["Block 1: context, qualifier grounding_source"]
    Q["query"] --> B2["Block 2: question, qualifier query"]
    A["answer"] --> B3["Block 3: answer, no qualifier"]
    B1 --> AG["apply_guardrail with source OUTPUT"]
    B2 --> AG
    B3 --> AG
    AG --> R{"action"}
    R -->|GUARDRAIL_INTERVENED| BL["return True, joined outputs text"]
    R -->|other| OK["return False, None"]
```

The qualifiers tell Bedrock which text is the source of truth, which is the question, and which is the answer to be judged.

## Two ways to read the result

```mermaid
sequenceDiagram
    participant Main as main()
    participant Sum as summarize_grounding
    participant Chk as check_output
    participant Bedrock as Bedrock apply_guardrail

    Main->>Sum: Case A, grounded answer
    Sum->>Bedrock: OUTPUT with 3 blocks
    Bedrock-->>Sum: full response
    Sum->>Sum: print action and each filter type, score, threshold, action
    Sum->>Sum: warn if no contextualGroundingPolicy found
    Main->>Sum: Case B, hallucinated answer
    Sum->>Bedrock: OUTPUT with 3 blocks
    Bedrock-->>Sum: full response
    Main->>Chk: hallucinated answer
    Chk->>Bedrock: OUTPUT with 3 blocks
    Bedrock-->>Chk: response
    Chk-->>Main: blocked, message
```

`summarize_grounding` keeps the full response so you can see why a case passed or failed. `check_output` collapses it to a bool, the same as the input gate.
