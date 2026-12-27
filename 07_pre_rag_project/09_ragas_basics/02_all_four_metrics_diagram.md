# 02: All four RAGAS metrics

Diagrams for `02_all_four_metrics.py`.

## Problem we are solving

One score tells you little. A RAG answer can be wrong because retrieval missed the right text, because it pulled in noise, because the model made things up, or because it did not answer the question.
In this exercise you score a 3-question dataset with `faithfulness`, `answer_relevancy`, `context_precision` and `context_recall`. You also add a local embeddings model, because `answer_relevancy` needs one and Groq has no embeddings API.
Then you print per-sample scores, not just the averages.
Done when: you see a score for each of the 4 metrics, for each of the 3 questions.

## Inputs and metrics

```mermaid
flowchart TB
    L["build_judge_llm(): Groq via ChatOpenAI"] --> E
    M["build_judge_embeddings(): local all-MiniLM-L6-v2"] --> E
    D["GOLDEN_DATASET: 3 rows of question, answer, contexts, ground_truth"] --> E["evaluate with 4 metrics"]
    E --> R["print(result) aggregate"]
    E --> P["result.to_pandas(): per-sample table"]
```

The judge LLM is used by all four metrics. The embeddings model is used by `answer_relevancy`.

## What each metric looks at

```mermaid
flowchart LR
    F["faithfulness"] --> F1["answer vs contexts: is the answer supported?"]
    A["answer_relevancy"] --> A1["answer vs question: does it address what was asked?"]
    CP["context_precision"] --> CP1["contexts vs question and ground_truth: are the retrieved chunks useful?"]
    CR["context_recall"] --> CR1["ground_truth vs contexts: is everything needed in what was retrieved?"]
```

Precision penalizes retrieved text that was not needed. Recall penalizes needed information that was not retrieved.
