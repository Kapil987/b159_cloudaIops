# Build plan

One step, one problem. Each step adds to the one before and runs on its own.

| Step | Problem | What we add | Requirements | In the full app |
|---|---|---|---|---|
| 1 | The model invents our refund policy | Basic RAG, traced in LangSmith | F1, F2, N2, N7 | Bifrost, Qdrant server |
| 2 | We can't prove it is good | Ground truth and RAGAS | N1 | Same |
| 3 | It confuses similar codes | Hybrid search | F3 | Postgres full-text search |
| 4 | A passenger can read manager limits | Access filter inside the search | F4 | Same filter, role from Auth0 |
| 5 | Uploads block, a crash loses files, old rules still show | Approval, queue, worker, versions | F5, F6, N4, N5 | S3, Redis Streams, Postgres |
| 6 | "Hi" searches the documents | Planner and memory | F7 | LangGraph, Redis and Zep |
| 7 | Unsafe or invented answers get through | Bedrock Guardrails | N6 | Same |
| 8 | Did all this help? | Run RAGAS again and compare | N1 | Same |
| 9 | The user stares at a spinner | Page with live progress | N8 | Same idea, plus login (N3) |

The full app has the same parts. Each small part is replaced by a service that can handle many users.
