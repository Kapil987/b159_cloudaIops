# Step 05 - Background job with status polling (FastAPI)

**Builds toward** (in `10_hr_agent_agentcore`): agent/main.py -> screen
**Needs:** Nothing. The pipeline is faked with `asyncio.sleep`.

## Problem to solve
Parsing many PDFs with an LLM takes a long time. A browser request that waits that long times out and the user stares at a frozen page.

- **In:** a POST with 1 JD PDF and N resume PDFs
- **Out:** an immediate `{"job_id": ..., "status": "running"}`, then the client asks `/status` until it says `completed` and fetches `/result`
- **Trap:** a non-PDF upload must be rejected with 400, and an unknown `job_id` must give 404.

## TODO
Open `05_job_api.py`, search for `TODO`, fill each one in order.

- [ ] `run_job`: update `JobState` through running, completed or failed
- [ ] `create_job`: validate PDFs, store state, start the task, return at once
- [ ] `job_status` and `job_result` with a 404 for unknown ids
- [ ] Try it in the browser at `/docs`

## Run
```bash
cd 05_job_api
uv run python 05_job_api.py                       # self-check
uv run uvicorn 05_job_api:app --reload --port 8000   # then open /docs
```

The file ends with a self-check. Step is done when it prints `Step 05 OK`.

## How it works
```mermaid
sequenceDiagram
    participant UI
    participant API
    participant Task as run_job (background)
    UI->>API: POST /v1/jobs (PDFs)
    API->>API: validate, JOBS[id] = running
    API-)Task: asyncio.create_task
    API-->>UI: {job_id, status: running}
    loop every second
        UI->>API: GET /v1/jobs/{id}/status
        API-->>UI: running + last logs
    end
    Task->>Task: parse JD and resumes
    Task->>API: state.status = completed
    UI->>API: GET /v1/jobs/{id}/result
    API-->>UI: payload
```
`JOBS` is a dict in memory. One server process only, and a restart loses every job. That is fine for a POC and a good thing to be able to explain.

The real project solves the same problem in another way. It has no job id and no polling. The agent keeps one connection open and sends each progress line with `yield`.

## Think about
1. Why return a `job_id` instead of waiting for the result in the POST?
2. What breaks if you run uvicorn with 2 workers?

Stuck? The reference code is in `../solutions/05_job_api.py`. Try for 15 minutes first.
