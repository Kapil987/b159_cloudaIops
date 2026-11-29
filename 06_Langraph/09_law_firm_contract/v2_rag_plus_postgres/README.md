# v2: RAG + Postgres + router

v1 plus a database of exact facts, and a router that decides which agent to use.

```mermaid
flowchart TD
    S([question + client_id]) --> R{router}
    R -- rag --> A[rag_agent]
    R -- metadata --> B[metadata_agent]
    R -- both --> B
    B -- contracts found --> A
    B -- no contracts, or route is metadata --> M[merge]
    A --> M
    M --> E([answer])
```

## What changed from v1

| New | Where | What it does |
|---|---|---|
| `router` | [graph.py](graph.py) | The LLM answers with one word: `rag`, `metadata` or `both`. Unsure means `both` |
| `metadata_agent` | [graph.py](graph.py) | The LLM picks **one** fixed query and a number of days. Our code runs it |
| Postgres table | [schema.sql](schema.sql), [seed.py](seed.py) | One row per contract: dates, notice days, auto-renew flag, value |
| Fixed queries | [db.py](db.py) | `expiring_within`, `auto_renewing_within`, `find_by_counterparty`, `list_contracts` |
| `merge` | [graph.py](graph.py) | Now gets facts **and** passages: dates from the facts, wording from the passages |
| Trace panel | [app.py](app.py) | Shows the route, the query chosen, the rows, and the passages |

## Run

From the project root, after the setup in the [main README](../README.md):

```bash
docker compose -f v2_rag_plus_postgres/docker-compose.yml up -d
uv run python v2_rag_plus_postgres/seed.py
uv run streamlit run v2_rag_plus_postgres/app.py
```

`seed.py` can be run again at any time. To test the graph without the UI: `uv run python v2_rag_plus_postgres/graph.py`.

## Two design choices worth reading

**1. The LLM does not write SQL.** It chooses from four fixed queries. Our code adds `WHERE client_id = %s` to every one, using the login's `client_id`. Anything the model puts in its reply about the client is ignored. A model that writes free SQL could forget the filter, or be tricked into dropping it.

**2. `both` runs one agent, then the other.** For "auto-renew within 90 days and unlimited liability", Postgres first returns the three contracts that auto-renew soon (NOV-002, NOV-003, NOV-006). The Knowledge Base search is then limited to those three, which is why the clause check stays small and accurate. If Postgres finds nothing, the graph skips the Knowledge Base and says no contracts match.

Compare this with `8_tripadvisor_project`, where agents ran in parallel because none needed another's output.

## Try it

Same table as the [main README](../README.md#things-to-try). In the trace panel, check that:

- "Which contracts expire in the next 90 days?" routes to `metadata` and shows 4 rows.
- A clause question routes to `rag` and shows no rows.
- The Q3 question routes to `both`, and the passages come only from the shortlisted contracts.

## Think about it

- The router can be wrong. What does the user see when it is? Where would you log it?
- Why does `merge` tell the model to say which side the client is on?
- `AS_OF_DATE` is passed to the model and to the queries. What would go wrong if the model used its own idea of today?
- Add a fifth query. Which part of the graph needs to change, and which does not?
