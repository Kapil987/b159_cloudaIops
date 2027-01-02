# Step 08 - One-shot and human-in-the-loop endpoints

**Builds toward** (in `10_hr_agent_agentcore`): agent/main.py -> screen and contact, and app.py
**Needs:** Nothing. Uses `common/scoring.py` and a dry-run `common/actions.py`.

## Problem to solve
Borderline candidates (60%) are a judgment call. Code must not make it. One-shot is only for a batch where every case is clear.

- **In:** the payload from step 04 and a slot window
- **Out:** one-shot: everyone is processed in one call, but it refuses with status 409 if anybody is borderline. HITL: the API stops, shows the borderline list, waits for approve or reject per person, then finalizes.
- **Trap:** HR forgets to decide on someone. That person must not be invited or rejected silently, so the API refuses until HR decides.

## TODO
Open `08_oneshot_and_hitl.py`, search for `TODO`, fill each one in order.

- [ ] `run_oneshot`: 409 if the manual_review group is not empty
- [ ] `start_hitl`: score, store the run, return the three lists
- [ ] `hitl_decision`: save approve or reject per candidate
- [ ] `hitl_finalize`: 409 while a manual candidate has no decision

## Run
```bash
cd 08_oneshot_and_hitl
uv run python 08_oneshot_and_hitl.py
```

The file ends with a self-check. Step is done when it prints `Step 08 OK`.

## How it works
```mermaid
flowchart TD
    subgraph One-shot
        A1["POST /oneshot"] --> B1["score"] --> C1{"anybody in<br/>manual_review?"}
        C1 -- no --> D1["act on all"]
        C1 -- yes --> E1["409: HR must decide first"]
    end
    subgraph HITL
        A2["POST /hitl/start"] --> B2["score and store in HITL_RUNS[run_id]"]
        B2 --> H["human sees manual_review list"]
        H --> D2["POST /hitl/decision (per candidate)"]
        D2 --> H
        H --> F["POST /hitl/finalize"]
        F --> K{"all decided?"}
        K -- no --> J["409"] --> H
        K -- yes --> G["approve -> selected, reject -> rejected"] --> I["act on all"]
    end
```
Both flows end in the same "act on all candidates" call, and neither of them lets code decide about the middle group. A wrong email about somebody's career can't be taken back.

The real project has no one-shot mode. HR can change every decision there and must confirm the whole list.

## Think about
1. Why does `finalize` copy the lists instead of editing the stored ones?
2. Where would you keep `HITL_RUNS` if the API ran on 3 servers?

Stuck? The reference code is in `../solutions/08_oneshot_and_hitl.py`. Try for 15 minutes first.
