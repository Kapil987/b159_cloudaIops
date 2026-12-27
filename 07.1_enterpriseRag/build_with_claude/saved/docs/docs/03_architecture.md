# Architecture

Rule: every component must point to a requirement. No requirement, no component.

| Component | Requirement | What breaks without it | Simpler option, and why not |
|---|---|---|---|
| Titan embeddings + Qdrant | F1 | "Phone charger" does not find "power bank" | Keyword search only. It misses different words with the same meaning |
| Postgres full-text search | F3 | DX-471 and DX-417 look almost the same to embeddings | Vectors only. They are weak on exact codes |
| Access list on every chunk | F4 | A passenger reads the compensation limits | Telling the model to keep a secret. It can be talked out of it |
| Auth0, with the token checked by our API | N3 | Anyone can claim to be a manager | Trusting the browser |
| S3 + Redis stream + worker | N4, N5 | The upload page freezes, and a crash loses the file | Processing inside the request |
| Approval and version columns | F5, F6 | Wrong or old rules get answered | Deleting old files by hand |
| LangGraph planner | F7 | "Hi" searches the refund policy | Always searching |
| Memory | F7 | The bot forgets the last question | Sending the full history every time |
| Bedrock Guardrails | N6 | Unsafe or invented answers reach the user | Prompt instructions only |
| LangSmith | N2, N1 | Nobody knows why an answer was wrong | Print statements |
| Ground truth + RAGAS | N1 | "It feels better" is our only proof | Reading a few answers by eye |
| Bifrost gateway | N7 | Changing the model means changing code | Model name in every file |
| Streaming (SSE) | N8 | The user stares at a spinner | One slow response |

```mermaid
flowchart TB
    subgraph ASK["Asking a question"]
        U["User"]:::u --> GI["Input guardrail"]:::g --> ME["Memory"]:::m --> PL{"Planner"}:::p
        PL -- "document" --> HS["Hybrid search<br/>+ access filter"]:::s --> LLM["Nova or Claude"]:::l --> GO["Output guardrail"]:::g --> ANS["Answer + source"]:::r
        PL -- "small talk" --> CH["Chat"]:::l --> ANS
    end
    subgraph ADD["Adding a document"]
        UP["Staff upload"]:::u --> AP{"Manager<br/>approves?"}:::p -- "yes" --> Q["Redis queue"]:::m --> W["Worker"]:::s --> DB["Qdrant + Postgres"]:::d
    end
    DB -.-> HS
    LS["LangSmith + RAGAS"]:::x -.-> LLM
    classDef u fill:#2563EB,stroke:#1E3A8A,color:#fff
    classDef g fill:#DC2626,stroke:#7F1D1D,color:#fff
    classDef m fill:#0891B2,stroke:#164E63,color:#fff
    classDef p fill:#F59E0B,stroke:#78350F,color:#111
    classDef s fill:#059669,stroke:#064E3B,color:#fff
    classDef l fill:#7C3AED,stroke:#4C1D95,color:#fff
    classDef d fill:#D97706,stroke:#78350F,color:#fff
    classDef r fill:#16A34A,stroke:#14532D,color:#fff
    classDef x fill:#6B7280,stroke:#374151,color:#fff
```
