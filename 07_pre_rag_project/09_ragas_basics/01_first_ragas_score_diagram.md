# 01: First RAGAS score (faithfulness)

Diagrams for `01_first_ragas_score.py`.

## Problem we are solving

A team ships a RAG chatbot and checks answers by eye. Nobody can say whether answers are actually backed by the retrieved text or are partly made up.
In this exercise you build an LLM judge (Groq through a `ChatOpenAI` client, wrapped for RAGAS) and score one hand-written sample with the `faithfulness` metric only.
The sample is a faithful answer on purpose, so you know what a good score looks like.
Done when: the script prints a result with a `faithfulness` score near 1.0.

## Setup to score

```mermaid
flowchart TB
    A["build_judge_llm(): ChatOpenAI with Groq base_url and GROQ_API_KEY"] --> B["LangchainLLMWrapper"]
    D["Dataset: question, answer, contexts, ground_truth (1 row)"] --> E["evaluate(dataset, metrics=[faithfulness], llm=judge_llm)"]
    B --> E
    E --> F["print(result)"]
```

Only an LLM is needed for this metric, so no embeddings model is passed.

## What the judge does

```mermaid
sequenceDiagram
    participant R as ragas evaluate
    participant J as Judge LLM (Groq)

    R->>J: break the answer into claims
    J-->>R: list of claims
    R->>J: is each claim supported by the context?
    J-->>R: yes or no per claim
    R-->>R: faithfulness = supported claims / total claims
```

A faithful answer has every claim supported by the context, so the score is high. The number is only as reliable as the judge model.
