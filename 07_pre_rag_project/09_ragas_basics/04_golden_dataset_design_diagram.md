# 04: Designing a golden dataset

Diagrams for `04_golden_dataset_design.py`.

## Problem we are solving

A team runs RAGAS on questions and answers they made up in five minutes, with the "correct" answer copied from the bot's own output. The scores look great and mean nothing.
In this exercise you write 5 employee questions against a small knowledge base. For each one you write the pipeline's answer (one deliberately a bit wrong), the contexts a retriever would return, and a ground truth you write independently.
Then you score all four metrics with the judge LLM and the local embeddings model.
Done when: you get a per-sample table and your deliberately wrong answer scores lower, on at least one metric, than the correct ones.

## Building the dataset

```mermaid
flowchart TB
    KB["KNOWLEDGE_BASE: 4 short policy statements"] --> Q["5 questions"]
    Q --> A["answer: what the pipeline said, one subtly wrong"]
    KB --> C["contexts: the KB strings a retriever would return"]
    KB --> G["ground_truth: correct answer, written on its own"]
    A --> D["Dataset.from_dict"]
    C --> D
    G --> D
    Q --> D
    D --> E["evaluate: 4 metrics with judge LLM and embeddings"]
    E --> T["per-sample table"]
```

The `ground_truth` must not be copied from `answer`. If it is, the scores only measure how well the answer matches itself.

## What to check afterwards

```mermaid
flowchart LR
    T["Per-sample scores"] --> W{"Wrong answer scored lower?"}
    W -- yes --> Y["Note which metric caught it"]
    W -- no --> N["Error was too subtle for the metric"]
```

Which metric drops tells you what kind of mistake it can see. In this script the wrong answer is only checked by reading the scores yourself.
