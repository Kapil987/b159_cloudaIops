# kb.py explained

`kb.py` searches the Bedrock Knowledge Base for contract chunks. It only ever searches **one client's** contracts.

---

## 0. What is a chunk?

- A contract is long, so before it is stored in the Knowledge Base it is cut into small pieces of text. Each piece is a **chunk**.
- A chunk is usually a few sentences or a paragraph, for example one clause or part of one.
- When you ask a question, the Knowledge Base does not return whole contracts. It returns the few chunks whose meaning is closest to the question.
- Each chunk comes back with its text, the document it came from, and metadata (`contract_id`, `counterparty`).

Example: one contract might be stored as 30 chunks. A question about liability may match only 2 or 3 of them.

So `k` in this file means "how many of these chunks to bring back".

---

## 1. The line `k = min(max(k, 4 * len(contract_ids)), 50)`

### What `k` is
- `k` = how many chunks we ask the Knowledge Base to return.
- The default is `5`.

### Read it from the inside out

| Part | Meaning |
| --- | --- |
| `4 * len(contract_ids)` | 4 chunks for every contract the user asked about |
| `max(k, ...)` | Take the bigger of the caller's `k` and that number. So `k` never shrinks below what the contracts need |
| `min(..., 50)` | But never go above 50, which is the cap |

### Why it exists
The search ranks **all chunks from the contracts in scope** by how close they are to the question, then returns the top `k`. It does not care which contract a chunk belongs to. So one contract with a lot of matching text can take every slot.

**Example (the numbers are made up to show the idea)**

Postgres shortlists 6 Nova contracts that auto-renew within 90 days: NOV-001 CloudServe, NOV-002 Prime Logistics, NOV-003 BrightMart, NOV-004 QuickShip, NOV-005 Orbit Payments, NOV-006 Greenline.

The attorney asks: *"Which of these have unlimited liability?"*

The search ranks the chunks by closeness to the question. Say the top results look like this:

| Rank | Chunk from | Why it scores high |
| --- | --- | --- |
| 1 | NOV-001 CloudServe | Liability clause, full text |
| 2 | NOV-001 CloudServe | Liability carve-outs |
| 3 | NOV-001 CloudServe | Indemnity, also about losses |
| 4 | NOV-001 CloudServe | Limitation of liability, definitions |
| 5 | NOV-001 CloudServe | Liability for data breach |
| 6 | NOV-003 BrightMart | "shall be liable for all losses" |
| 7 | NOV-004 QuickShip | similar wording |
| ... | ... | ... |

- With `k = 5`, you get ranks 1 to 5. **All five are CloudServe.**
- BrightMart and QuickShip, which may be the contracts that really have unlimited liability, never reach the LLM.
- The LLM only sees CloudServe text, so it answers about CloudServe, or says nothing was found. It has no way to know it missed five contracts. That is the "silent" part.

With the line in question, `k` becomes `max(5, 4 * 6) = 24`. Ranks 6, 7 and the rest now fit, so the other contracts have a good chance of showing up.

```mermaid
flowchart TB
    S["<b>Ranked search results</b><br/>1 to 5: CloudServe<br/>6: BrightMart<br/>7: QuickShip<br/>8 to 24: the other contracts"]

    S --> A["<b>k = 5</b><br/>keep ranks 1 to 5"]
    S --> B["<b>k = 24</b><br/>keep ranks 1 to 24"]

    A --> A1["LLM sees only CloudServe<br/>5 contracts silently missing"]
    B --> B1["LLM sees CloudServe, BrightMart,<br/>QuickShip and the rest"]

    classDef bad fill:#DC2626,stroke:#7F1D1D,color:#fff
    classDef good fill:#16A34A,stroke:#14532D,color:#fff
    class A1 bad
    class B1 good
```

Giving each contract about 4 slots (`4 * len(contract_ids)`) makes it likely that every contract in scope shows up. It is not a guarantee: a contract whose chunks score low can still fall outside the top 24.

### Examples

| `contract_ids` | `k` passed in | `4 * len` | `max(k, 4*len)` | Final `k` |
| --- | --- | --- | --- | --- |
| none | 5 | not run | not run | **5** (the `if` is skipped) |
| 1 contract | 5 | 4 | 5 | **5** |
| 3 contracts | 5 | 12 | 12 | **12** |
| 6 contracts | 5 | 24 | 24 | **24** |
| 20 contracts | 5 | 80 | 80 | **50** (capped) |
| 2 contracts | 30 | 8 | 30 | **30** (caller asked for more, so it is kept) |

### Things to know
- It only runs when `contract_ids` is given. With no list, `k` stays as passed.
- With more than 12 contracts, 4 per contract is no longer guaranteed, because of the cap of 50. (The cap is probably there to keep the response and the LLM prompt a sensible size. That is my guess, the code does not say.)
- The "4" and "50" are plain numbers chosen by the author, not Bedrock rules.

---

## 2. The whole file, piece by piece

### Top docstring
The filter is built **in code** from the `client_id` that comes from login. The LLM never writes it. This is the confidentiality guarantee: even if the model makes a mistake, it cannot ask for another client's contracts.

### `_client()`
- Creates the `bedrock-agent-runtime` boto3 client.
- `@lru_cache(maxsize=1)` means it is created once and reused, not rebuilt on every call.

### `build_filter(client_id, contract_ids=None)`
Builds the metadata filter sent to Bedrock.

- Always has the condition: `client_id equals <this client>`.
- If `contract_ids` is given, adds: `contract_id in [...]`.
- Bedrock's `andAll` needs 2 or more conditions. So with one condition it returns that condition alone, and with two it wraps them in `andAll`.

Result examples:
```python
# only client
{"equals": {"key": "client_id", "value": "NOVA"}}

# client + specific contracts
{"andAll": [
    {"equals": {"key": "client_id", "value": "NOVA"}},
    {"in": {"key": "contract_id", "value": ["NOV-001", "NOV-002"]}},
]}
```

### `retrieve(question, client_id, contract_ids=None, k=5)`
Step by step:

1. **Check `KB_ID`.** If it is empty, stop with a clear error telling you to set it in `.env`.
2. **Adjust `k`.** The line explained in section 1.
3. **Pick the config name.** Both KB types take the same settings under different names:
   - `managed` uses `managedSearchConfiguration`
   - otherwise `vectorSearchConfiguration`
4. **Call Bedrock `retrieve`** with the question text, `numberOfResults = k`, and the filter from `build_filter`. Bedrock applies the filter on metadata **before** returning any text.
5. **Handle a wrong KB type.** If the error mentions `SearchConfiguration`, the `KB_TYPE` in `.env` is probably the wrong one. It raises a friendlier message suggesting the other type. Any other error is re-raised as is.
6. **Shape the results.** For each hit it builds a dict:
   - `text`: the chunk
   - `source`: the S3 URI of the document
   - `contract_id` and `counterparty`: from the metadata (empty string if missing)

### `label(p)`
Makes a short citation for a chunk, like `NOV-001 CloudServe Inc`. If both fields are empty, it falls back to the S3 `source`. This is what lets the lawyer see **which document** an answer came from.

---

## 3. Flow in one picture

```mermaid
flowchart TD
    A["retrieve(question, client_id, contract_ids, k)"] --> B{"KB_ID set?"}
    B -- No --> X["RuntimeError"]
    B -- Yes --> C{"contract_ids given?"}
    C -- Yes --> D["k = min(max(k, 4 x count), 50)"]
    C -- No --> E["keep k"]
    D --> F["build_filter(client_id, contract_ids)"]
    E --> F
    F --> G["Bedrock retrieve with filter"]
    G --> H["Return list of chunks: text, source, contract_id, counterparty"]
    H --> I["label(p) for citations"]
```

---

## 4. What happens in V1
In v1, `contract_ids` doesn't come from anywhere. v1 never passes it, so it stays at its default, `None`.

**The call**
- [v1_rag_only/graph.py:39](42_course_Sep/06_Langraph/09_law_firm_contract/v1_rag_only/graph.py#L39) is `retrieve(state["question"], state["client_id"])`.
- That is two arguments. The third parameter, `contract_ids`, takes its default from the signature at [kb.py:31](42_course_Sep/06_Langraph/09_law_firm_contract/common/kb.py#L31): `contract_ids: list[str] | None = None`.

**What `None` does in `retrieve()`**
- `if contract_ids:` is false, so the `k = ...` adjustment is skipped and `k` stays at 5.
- `build_filter(client_id, None)` returns only `{"equals": {"key": "client_id", "value": "nova_foods"}}`.
- Bedrock searches all of that client's contracts and returns the top 5 chunks.

**Why v1 has no list**
- v1 has no Postgres step, so nothing finds a shortlist of contracts.
- v2 adds Postgres. Its `rag_agent` builds `ids` from `state["contracts"]` and passes them as the third argument.

## 5. Who calls `build_filter`, and where do its arguments come from?

`build_filter` has one caller: `retrieve()` in this file. `retrieve()` is called by the `rag_agent` node of the v1 and v2 graphs. v3 reuses the v2 graph.

### Example question

Logged in as a Nova Foods attorney. The question: *"Which contracts auto-renew within 90 days and have unlimited liability?"*

```mermaid
sequenceDiagram
    autonumber
    participant U as Attorney (browser)
    participant A as App (Streamlit / FastAPI)
    participant G as v2 graph.py
    participant PG as Postgres (db.py)
    participant R as kb.retrieve()
    participant F as kb.build_filter()
    participant B as Bedrock Knowledge Base

    U->>A: logs in, then asks the question
    Note over A: client_id = "nova_foods"<br/>taken from the login / signed session cookie
    A->>G: graph.invoke({question, client_id: "nova_foods"})
    G->>G: router → route = "both"
    G->>PG: metadata_agent: auto_renewing_within(client_id, days=90)
    PG-->>G: state["contracts"] = NOV-001, NOV-003, NOV-004
    Note over G: rag_agent builds the list:<br/>ids = ["NOV-001", "NOV-003", "NOV-004"]
    G->>R: retrieve(question, "nova_foods", ids)
    Note over R: k = min(max(5, 4 x 3), 50) = 12
    R->>F: build_filter("nova_foods", ids)
    F-->>R: {"andAll": [client_id equals nova_foods,<br/>contract_id in [NOV-001, NOV-003, NOV-004]]}
    R->>B: retrieve(text, numberOfResults=12, filter)
    B-->>R: chunks from those 3 contracts only
    R-->>G: state["chunks"] (text, source, contract_id, counterparty)
    G->>G: merge → LLM writes the answer with citations
    G-->>A: state["answer"]
    A-->>U: answer shown
```

### Same call with different inputs

```mermaid
flowchart LR
    subgraph v1["v1: rag_agent"]
        V1["retrieve(question, state['client_id'])"]
    end
    subgraph v2["v2 / v3: rag_agent"]
        V2["ids = contract ids from Postgres, or None<br/>retrieve(question, state['client_id'], ids)"]
    end

    V1 --> RT["kb.retrieve(question, client_id, contract_ids)"]
    V2 --> RT
    RT --> BF["kb.build_filter(client_id, contract_ids)"]

    BF --> O1["contract_ids = None<br/>→ {equals client_id}"]
    BF --> O2["contract_ids = [NOV-001, NOV-003, NOV-004]<br/>→ {andAll: [equals client_id, in contract_id]}"]
```

### Argument sources

| Argument | Where it starts | Who can change it |
| --- | --- | --- |
| `client_id` | The login. v1/v2 Streamlit: `user["client_id"]`. v3: the signed session cookie, never the request body | Not the LLM, not the user's question |
| `contract_ids` | v1: not passed (`None`). v2/v3: the rows Postgres returned in `state["contracts"]`, or `None` if empty | Only the Postgres query result. The LLM only picks which fixed query to run |
| `k` | Default `5` in `retrieve()`, raised by the `4 x len(contract_ids)` line | Code only |

Because both filter values come from code and the database, the model cannot widen the search to another client's contracts.
