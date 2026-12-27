# 03: Real Bedrock rerank call (stretch)

Diagrams for `03_bedrock_rerank_stretch.py`.

## Problem we are solving

Exercises 1 and 2 used a keyword counter as the reranker. A keyword counter cannot tell that "twenty paid days off" answers a question about "vacation days", so it is not usable in a real product.
In this exercise you call Amazon Bedrock's rerank model directly through `boto3` (`bedrock-agent-runtime`), sending the query and 3 documents and reading back relevance scores.
This one is optional and needs AWS credentials with rerank model access.
Done when: the script prints 3 lines of `score  text`, best first, with the "twenty paid days off" document scoring above the portal and kitchen ones.

## Request and response

```mermaid
sequenceDiagram
    participant Script as bedrock_rerank
    participant Bedrock as bedrock-agent-runtime

    Script->>Script: build sources: one INLINE TEXT document per string
    Script->>Bedrock: rerank(queries, sources, model arn, numberOfResults=top_k)
    Bedrock-->>Script: results with index and relevanceScore, best first
    Script->>Script: map each index back to documents[index]
    Script-->>Script: list of text and relevance_score dicts
```

Bedrock returns indices and scores, not the document text, so the script looks the text up from its own list.

## Where it sits

```mermaid
flowchart LR
    A["Candidates from vector search"] --> B["boto3 rerank call"]
    B --> C["Reordered documents with relevance scores"]
    G["Gateway used for chat and embeddings"] -. "not used for rerank" .-> B
```

Rerank does not fit the chat or embeddings request shape, so it goes straight to Bedrock instead of through the gateway.
