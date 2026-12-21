# Teaching script: Law Firm Contract Assistant

How to use this: read the **Say** parts in your own words. **Show** tells you what to put on screen. **Ask** is a pause for the class. Total time is about 75 to 90 minutes, or split it into two sessions (break after v1).

Images you have: the `common` room, v1 (one clerk), v2 (router and records officer), v3 (front door), and the `kb.py` filing clerk. The script says where each goes.

---

## The whole session on one page

Show this first, and come back to it at each step.

```mermaid
flowchart LR
    P["<b>1. Problem</b><br/>300 contracts,<br/>4 kinds of question"]:::p
    R["<b>2. Requirements</b><br/>what it does,<br/>what it must never do"]:::r
    C["<b>3. common</b><br/>shared rules and tools"]:::c
    V1["<b>4. v1</b><br/>RAG only<br/>meaning, no facts"]:::v1
    V2["<b>5. v2</b><br/>router + Postgres<br/>facts + meaning"]:::v2
    V3["<b>6. v3</b><br/>FastAPI web app<br/>same brain, real door"]:::v3

    P --> R --> C --> V1 -- "fails on dates" --> V2 -- "only a demo UI" --> V3

    classDef p fill:#4F46E5,stroke:#312E81,color:#fff
    classDef r fill:#D97706,stroke:#78350F,color:#fff
    classDef c fill:#059669,stroke:#064E3B,color:#fff
    classDef v1 fill:#0891B2,stroke:#164E63,color:#fff
    classDef v2 fill:#7C3AED,stroke:#4C1D95,color:#fff
    classDef v3 fill:#DB2777,stroke:#831843,color:#fff
```

---

## 0. Hook (3 min)

**Say**
- "Imagine you are an attorney. Your client has 300 contracts. Your boss asks: which ones renew in the next 90 days, and which of those leave us with unlimited liability? You have until lunch."
- "Today we build the assistant that answers that. We will build it three times, and each time it will fail in a way that tells us what to build next."

**Ask**
- "How would you do this today, with no AI?" (Expect: open every PDF, Ctrl+F, a spreadsheet.)
- "What would go wrong?" (Expect: missed one, different wording, wrong client's file.)

**Show:** [lf_contract_problem.md](lf_contract_problem.md), the "who is who" diagram.

---

## 1. The problem (8 min)

**Say**
- "The contracts are not between the law firm and the client. They are the client's contracts with vendors and landlords. The firm tracks them."
- "Auto-renewal is the trap. Miss the notice date and the client is locked in for another year."
- "Unlimited liability: if something goes wrong, who pays, and how much? For a buyer it protects them. For a seller it is a risk. The same sentence can be good or bad depending on which side your client is on."

**Show:** the four-question table from section 7 of the problem doc.

| # | Question | Needs |
|---|---|---|
| 1 | Which contracts expire in the next 90 days? | exact dates |
| 2 | What does the liability clause say in the CloudServe contract? | meaning in the text |
| 3 | Which auto-renew within 90 days and have unlimited liability? | both |
| 4 | Draft a warning email | findings plus an action (not built) |

```mermaid
flowchart LR
    Q["Attorney's question"]:::q --> T{"What does it need?"}:::t
    T --> D["<b>Exact facts</b><br/>dates, flags, amounts<br/>Q1"]:::d
    T --> X["<b>Meaning in the text</b><br/>clauses, wording<br/>Q2"]:::x
    T --> B["<b>Both, in order</b><br/>Q3"]:::b
    T --> A["<b>Facts + an action</b><br/>Q4, not built"]:::a

    classDef q fill:#2563EB,stroke:#1E3A8A,color:#fff
    classDef t fill:#F59E0B,stroke:#78350F,color:#111
    classDef d fill:#0891B2,stroke:#164E63,color:#fff
    classDef x fill:#DB2777,stroke:#831843,color:#fff
    classDef b fill:#7C3AED,stroke:#4C1D95,color:#fff
    classDef a fill:#6B7280,stroke:#374151,color:#fff
```

**Ask**
- "Which of these could a normal database answer? Which could not?" (Q1 yes, Q2 no, Q3 half.)
- "Why would a keyword search for 'unlimited liability' miss a contract?" (The contract says 'shall be liable for all losses'.)

---

## 2. Requirements: how we decide what to build (8 min)

**Say**
- "Before code, we ask two things: what must it do, and what must it never do or be."
- "We did not guess. We collected real questions from attorneys, then sorted each one by what information it needs. That sorting gave us the architecture."

**How to gather them (teach this as a method)**
1. Sit with the users. Collect 10 to 20 real questions, in their words.
2. Sort the questions by what each one needs: exact facts, meaning in text, both, or an action.
3. Ask "what is the worst thing that could happen?" That question produces the non-functional list.
4. Write down how you will test each requirement.

**From requirement to design (show this, then ask "what would you build?")**

```mermaid
flowchart LR
    R1["Needs exact dates"]:::req --> D1["Postgres table<br/>one row per contract"]:::des
    R2["Needs meaning in text"]:::req --> D2["Knowledge Base<br/>search by meaning"]:::des
    R3["Needs both, in order"]:::req --> D3["Router + agents<br/>run one after the other"]:::des
    R4["Never mix clients"]:::nfr --> D4["client_id from login<br/>filter written in code"]:::des
    R5["Lawyer must trust it"]:::nfr --> D5["Citations + trace panel"]:::des
    R6["Same answer every demo"]:::nfr --> D6["Fixed AS_OF_DATE"]:::des

    classDef req fill:#D97706,stroke:#78350F,color:#fff
    classDef nfr fill:#DC2626,stroke:#7F1D1D,color:#fff
    classDef des fill:#059669,stroke:#064E3B,color:#fff
```

Orange boxes are functional needs. Red boxes are non-functional needs. Green boxes are what we built because of them.

**Functional requirements (what it does)**
- Answer questions about a contract's wording.
- Answer questions about dates, flags and amounts.
- Answer questions that need both.
- Cite the contract behind every answer.
- Show which steps ran, so the attorney can check.

**Non-functional requirements (how well, how safe)**
- **Confidentiality:** one client must never see another's contracts. This is the most important one.
- **Trust:** an attorney will not use an answer they cannot trace.
- **Accuracy on dates:** a wrong date can cost money, so dates must come from exact data, not from model memory.
- **Repeatable demo:** a fixed "today" (`AS_OF_DATE`), so the answer is the same each time.
- **Speed and cost:** show progress quickly, keep the model calls small.

**Ask**
- "Which requirement above would make you reject the whole project if it failed?" (Confidentiality.)
- "How would you test that one?" (Log in as client B, ask about client A's contract, expect nothing.)

---

## 3. The `common` folder: the shared supply room (8 min)

**Show:** the `common` image.

**Say**
- "Before v1, we ask: what do all versions need? We put that in one place so no version copies it."

| File | What it is | Why shared |
|---|---|---|
| `config.py` | keys, region, KB id, the fake "today" | one place for settings |
| `llm.py` | one helper to call the chat model | v1, v2, v3 all call the model the same way |
| `kb.py` | search the Knowledge Base, for one client only | the filter must be written once and trusted |
| `users.py` | the mock login: who is Priya, which client | the badge |
| `sample_data.py` | one list of contracts | both stores are filled from it, so they cannot disagree |

```mermaid
flowchart TB
    subgraph COMMON["common/ : written once, used by v1, v2 and v3"]
        CF["config.py<br/>keys, KB id, fake today"]:::c
        LL["llm.py<br/>call the chat model"]:::c
        KB["kb.py<br/>search, one client only"]:::k
        US["users.py<br/>mock login, client_id"]:::c
        SD["sample_data.py<br/>one list of contracts"]:::c
    end
    V1["v1"]:::v1 --> COMMON
    V2["v2"]:::v2 --> COMMON
    V3["v3<br/>reuses v2 graph"]:::v3 --> V2

    classDef c fill:#059669,stroke:#064E3B,color:#fff
    classDef k fill:#F59E0B,stroke:#78350F,color:#111
    classDef v1 fill:#0891B2,stroke:#164E63,color:#fff
    classDef v2 fill:#7C3AED,stroke:#4C1D95,color:#fff
    classDef v3 fill:#DB2777,stroke:#831843,color:#fff
```

**Show:** the `kb.py` image, then [common/kb_explained.md](common/kb_explained.md).

**Say (walk the filing clerk image, left to right)**
- "`retrieve` is the clerk at the desk. `build_filter` makes the stickers: always 'this client', and sometimes 'only these contracts'."
- "The filter runs inside Bedrock, before any text comes back. We do not search everything and then hide the answers."
- "Notice who writes the filter: our code, from the login. Not the model."

**Ask**
- "Why not let the LLM write the filter? It is smart enough." (A confused or tricked model could drop it. A code rule cannot be talked out of itself.)
- "Why is `client_id` never in a prompt?"

---

## 4. v1: RAG only (12 min)

**Show:** the v1 image, then the v1 flow in [v1_rag_only/README.md](v1_rag_only/README.md).

**Say**
- "We start with question 2, because it is the one a database cannot do."
- "RAG in one line: cut the contracts into chunks, turn each chunk into numbers, find the chunks closest in meaning to the question, and let the model answer from those chunks only."
- "v1 has two steps: `rag_agent` fetches chunks, `merge` writes a cited answer. The prompt says use ONLY the chunks."

```mermaid
flowchart LR
    Q(["question + client_id"]):::io --> RA["<b>rag_agent</b><br/>search chunks<br/>filter: this client"]:::a
    RA <--> KB[("Bedrock<br/>Knowledge Base")]:::s
    RA --> MG["<b>merge</b><br/>LLM writes cited answer<br/>from chunks only"]:::a
    MG --> ANS(["answer + sources"]):::io

    Q2["Q1: expiring in 90 days?"]:::bad -. "no date table,<br/>no today" .-> X["vague or wrong"]:::bad

    classDef io fill:#2563EB,stroke:#1E3A8A,color:#fff
    classDef a fill:#0891B2,stroke:#164E63,color:#fff
    classDef s fill:#F59E0B,stroke:#78350F,color:#111
    classDef bad fill:#DC2626,stroke:#7F1D1D,color:#fff
```

Blue is the data coming in and going out. Teal is the agents. Amber is the store. Red is where v1 fails.

**Demo (live)**
1. Log in as Priya. Ask: "What does the liability clause say in the CloudServe contract?" It works. Open **Chunks used** and match the answer to the text.
2. Log out, log in as Arjun, ask the same thing. Different client, different contract, different cap. The badge works.
3. Now ask: "Which contracts expire in the next 90 days?"

**Limitation: say it out loud, then show it**
- "It returns something vague or wrong. Why?"
- The search returns the top few chunks that sound like the question. It cannot scan every contract and compare dates. The model does not know today's date. Retrieval is for meaning, not for arithmetic.

**Ask**
- "What would happen if we asked for the top 100 chunks instead of 5?" (Cost, noise, still no date maths.)
- "Open `v1_rag_only/graph.py`, the `merge` function. The prompt says 'Answer the question using ONLY the contract chunks below.' Remove the word ONLY. What do you expect?" (Likely the model starts to mix in what it learned in training, such as a typical liability cap, and still sounds confident. Try it live: ask something the chunks cannot answer, like a governing-law question, and compare the two answers.)
- "Where in the v1 code does `contract_ids` come from?" (Nowhere. It defaults to `None`, so the whole client is searched.)

**One-line takeaway:** "v1 is good at *what does it say*. It is bad at *which ones, and when*."

---

## 5. v2: add Postgres and a router (18 min)

**Show:** the v2 image, then the sequence diagram in the main [README.md](README.md).

**Say**
- "Dates and flags are exact facts. They belong in a table, not in a search index. So we add Postgres: one row per contract."
- "Same contracts, two places. Full text lives in the Knowledge Base. Dates, flags and amounts live in Postgres. Each store does what it is good at."
- "Now something has to decide where a question goes. That is the router. The LLM replies with one word: `rag`, `metadata` or `both`. If it is unsure, we pick `both`."

```mermaid
flowchart TD
    S(["question + client_id"]):::io --> R{"<b>router</b><br/>rag, metadata or both"}:::r
    R -- "rag" --> RA["<b>rag_agent</b><br/>clause chunks"]:::k
    R -- "metadata" --> MA["<b>metadata_agent</b><br/>one fixed SQL query"]:::p
    R -- "both" --> MA
    MA <--> PG[("Postgres<br/>dates, flags, amounts")]:::s
    MA -- "both: contract ids found" --> RA
    MA -- "facts only, or none found" --> MG
    RA <--> KB[("Knowledge Base<br/>contract text")]:::s
    RA --> MG["<b>merge</b><br/>facts from SQL,<br/>wording from chunks"]:::m
    MG --> E(["cited answer"]):::io

    classDef io fill:#2563EB,stroke:#1E3A8A,color:#fff
    classDef r fill:#F59E0B,stroke:#78350F,color:#111
    classDef k fill:#DB2777,stroke:#831843,color:#fff
    classDef p fill:#0891B2,stroke:#164E63,color:#fff
    classDef s fill:#6B7280,stroke:#374151,color:#fff
    classDef m fill:#7C3AED,stroke:#4C1D95,color:#fff
```

Pink is meaning (text). Teal is facts (SQL). Purple is where they meet.

**Three design choices to stress**
1. **The model does not write SQL.** It picks one of four fixed queries (`expiring_within`, `auto_renewing_within`, `find_by_counterparty`, `list_contracts`). Our code adds `WHERE client_id = ...`. Free SQL could forget the filter.
2. **`both` runs in order, not in parallel.** Postgres first finds which contracts qualify. Only then does RAG read the clauses of those contracts. The second step needs the first one's output.
3. **The contract list narrows the search.** This is the moment `contract_ids` finally gets a value. Walk the `kb.py` image again: the green sticker "only these 3 contracts" appears.

**Demo**
1. "Which contracts expire in the next 90 days?" The route is `metadata`. Show the 4 rows in the trace panel.
2. "What does the liability clause say in the CloudServe contract?" The route is `rag`, no rows.
3. "Which contracts auto-renew within 90 days and have unlimited liability?" The route is `both`. Show that the chunks come only from the shortlisted contracts.

**Limitations of v2: say these, do not hide them**
- The router can be wrong. What does the user see then? Where would you log it?
- The four fixed queries cover only four kinds of question. A new kind of question needs a new query.
- It is a Streamlit demo: the script re-runs on every click, the user stares at a spinner, and only one person at a time is comfortable.
- The login is fake.
- Answers are only as good as the metadata in Postgres. If a date is wrong in the table, the answer is wrong and sounds confident.

**Ask**
- "Why did we not let both agents run at the same time to save time?" (The second needs the first one's result.)
- "Add a fifth query: 'contracts over 100,000 a year'. Which parts of the graph change, and which do not?" (A new function in `db.py` and a line in the prompt. The graph shape stays.)
- "The model says route is `rag` for question 3. What goes wrong?" (No date check. A plausible but incomplete answer.)
- "`AS_OF_DATE` is passed to the model. What if the model used its own idea of today?"

**One-line takeaway:** "v2 answers all three kinds of question, with the right tool for each."

---

## 6. v3: from demo to web app (12 min)

**Show:** the v3 image, then [v3_fastapi_ui/README.md](v3_fastapi_ui/README.md).

**Say**
- "v2 proved the agents work. v3 asks a different question: how do we put this in front of real users?"
- "Streamlit is great for a demo. But it re-runs the script on every click, you control little of the server, and every user waits for the whole answer."
- "So the agents stay exactly the same, and we change the shell around them." Show the v2 vs v3 table from the v3 README.

```mermaid
flowchart LR
    subgraph B["Browser"]
        L["Login page"]:::b
        UI["Chat page<br/>HTML, CSS, JS"]:::b
    end
    subgraph F["FastAPI server"]
        CK["signed cookie<br/>gives client_id"]:::f
        ST["/api/ask/stream<br/>body: question only"]:::f
    end
    subgraph G["Same v2 graph, unchanged"]
        AG["router, metadata_agent,<br/>rag_agent, merge"]:::g
    end

    L -- "pick attorney" --> CK
    UI -- "question" --> ST
    CK -. "client_id from session" .-> ST
    ST -- "astream" --> AG
    AG -- "one event per step" --> ST
    ST -- "live progress" --> UI

    classDef b fill:#DB2777,stroke:#831843,color:#fff
    classDef f fill:#0891B2,stroke:#164E63,color:#fff
    classDef g fill:#7C3AED,stroke:#4C1D95,color:#fff
```

Pink is what the user sees, teal is the new server, purple is the brain that did not change.

**Why FastAPI**
- **An API is reusable.** The same endpoint can serve a browser page, a mobile app or another service.
- **Live progress.** `astream` gives one event per agent, so the user sees "routing, searching, writing" after about a second instead of a ten-second spinner.
- **Real server behavior.** Routes are `async`, so the server stays free for other users while one question waits on Bedrock.
- **Proper login.** A signed cookie, checked on the server.
- **The graph needed no change.** It takes a dict and returns a dict, with no UI code inside. This is the point of the whole design.

**Be honest about what async does not do**
- It does not make one question faster. "Both" still has to wait for Postgres before the Knowledge Base search.

**Security point (stress this)**
- The request body has only `question`. There is no `client_id` field. The server looks up `client_id` from the session.
- Live demo: in DevTools, edit the request and add `"client_id": "greenfield_retail"` as Priya. Nothing changes.

**Demo**
1. Log in, click the three suggested questions, and watch the steps tick.
2. Open DevTools, Network, `ask/stream`, and watch events arrive.
3. Ask the expiry question and show the facts table, which renders as a real table.

**Limitations of v3**
- Still a **mock login**. The cookie is signed, so it cannot be edited, but anyone can pick any attorney. Real auth is next (see the Auth0 notes in folder 07).
- Needs Postgres and Bedrock reachable. For AgentCore, Postgres on `localhost` will not work. Use RDS or similar.
- Raw errors are shown in the page. Fine for a course, not for a product.
- Not tested end to end with a real Knowledge Base in this write-up.

**Ask**
- "Why not accept `client_id` from the browser if we check it?" (A check can have a bug. A field that does not exist cannot be forged.)
- "If 50 attorneys use it at once, what is the first thing that breaks?" (Bedrock rate limits, Postgres connections.)
- "Where would you put this in AWS?" (Page on a normal web host, thin backend, agents in AgentCore Runtime.)

---

## 7. Wrap-up (6 min)

**Show:** the three images side by side: v1, v2, v3. Then this:

```mermaid
flowchart LR
    V1["<b>v1</b><br/>RAG only"]:::v1 -- "limit: no exact dates<br/>fix: add Postgres + router" --> V2["<b>v2</b><br/>RAG + Postgres + router"]:::v2
    V2 -- "limit: demo UI, fake login<br/>fix: FastAPI, stream, cookie" --> V3["<b>v3</b><br/>web app"]:::v3
    V3 -- "limit: mock login, local Postgres<br/>next: real auth, cloud hosting" --> NX["<b>next</b><br/>real auth, AgentCore,<br/>Q4 with human approval"]:::nx

    classDef v1 fill:#0891B2,stroke:#164E63,color:#fff
    classDef v2 fill:#7C3AED,stroke:#4C1D95,color:#fff
    classDef v3 fill:#DB2777,stroke:#831843,color:#fff
    classDef nx fill:#6B7280,stroke:#374151,color:#fff
```

**Say (one line each)**
- **common:** write the rules once, so every version obeys them.
- **v1:** meaning without facts.
- **v2:** facts plus meaning, each in the right place.
- **v3:** the same brain with a real front door.

**What is not built:** question 4, the warning email. Ask: "Which parts of this would you allow the system to do alone, and which need a human to click approve?"

---

## Interview-style questions (use as a quiz, or a homework discussion)

**Basics**
1. What is a chunk, and why do we not return whole contracts?
2. Why can RAG not answer "which contracts expire in 90 days"?
3. Why is the contract data stored in two places?

**Design**
4. Why does the filter live in code and not in the prompt?
5. Why does the model choose from four fixed queries instead of writing SQL?
6. Why does `both` run in order? What would break if it ran in parallel?
7. What does `k = min(max(k, 4 * len(contract_ids)), 50)` protect against?

**Trade-offs**
8. What is the cost of "unsure means `both`"?
9. Streamlit vs FastAPI: when is Streamlit the better choice?
10. A client asks for a question type we have no query for. What are your options, and what does each risk?

**Failure thinking**
11. The router picks `rag` for a dates question. What does the user see? How would you catch this in production?
12. A date in Postgres is wrong. The answer is cited, confident and wrong. What would you add?
13. How do you test that client A never sees client B's contracts?
14. What would you log, and what would you never log, in a law-firm system?

**Stretch**
15. Where would a human approval step go if we add the warning email?
16. How would you measure whether v2's answers are correct before a law firm trusts them?

---

## Where each image goes

| Moment | Image |
|---|---|
| Section 3, start | `common` supply room |
| Section 3, `kb.py` walk | filing clerk (`build_filter`, `retrieve`, `k`, `label`) |
| Section 4 | v1: one clerk |
| Section 5 | v2: router and records officer |
| Section 6 | v3: front door |
| Section 7 | all three side by side |

## Tips for delivery
- Make every version fail on purpose before you fix it. Students remember the failure.
- Ask the question first, then pause for five seconds, then reveal the answer.
- Keep the badge idea alive. It starts in `common`, and it explains the login, the filter, and the missing `client_id` field in v3.
