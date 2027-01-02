# Step 09 - Streamlit front end and Docker

**Builds toward** (in `10_hr_agent_agentcore`): app.py and Dockerfile
**Needs:** Steps 05 and 08 finished (or `USE_SOLUTIONS=1`).

## Problem to solve
HR will not call APIs with curl. They need a page where they upload files, watch progress, click approve or reject, and see the result.

- **In:** PDFs picked in the browser
- **Out:** a page with parsed JSON, mode choice (one-shot or HITL), approve/reject buttons, and a final results table
- **Trap:** Streamlit reruns the whole script on every click. Without `st.session_state` the parsed data disappears when HR presses the next button.
- **Also:** it must start with one command (`docker compose up`) so anyone can run it.

## TODO
Open `09_streamlit_ui.py`, search for `TODO`, fill each one in order.

- [ ] Stage 1: upload, POST the job, poll, keep the payload in `st.session_state`
- [ ] Stage 2: run one-shot or start HITL
- [ ] HITL: approve/reject buttons per manual candidate, then Finalize (grey until everyone has a decision)
- [ ] Start API and UI together (below)
- [ ] Docker: write `Dockerfile.api`, `Dockerfile.ui` and a `docker-compose.yml` with 2 services (the real project needs only one `Dockerfile` for the page, because AgentCore runs the agent)

## Run
Terminal 1 (from `08_hr_project_stepwise_learning`):
```bash
uv run uvicorn api_glue:app --port 8000      # add USE_SOLUTIONS=1 to use the reference code
```
Terminal 2:
```bash
uv run streamlit run 09_streamlit_ui/09_streamlit_ui.py
```

The file ends with a self-check. Step is done when it prints `Step 09 OK`.

## How it works
```mermaid
flowchart LR
    U["Streamlit UI :8501"] -->|"POST /v1/jobs + poll"| API["FastAPI :8000<br/>api_glue = step 05 + step 08"]
    U -->|"/v1/next/oneshot"| API
    U -->|"/v1/next/hitl/*"| API
    U -. "st.session_state keeps payload, run, final" .- U
```
Streamlit reruns the whole script on every click. Without `st.session_state` the parsed payload would vanish on the next button press. That is the main thing to understand in this step.

Docker part: one image for the API (`uvicorn`), one for the UI (`streamlit run`), and compose wires `API_URL=http://api:8000` so the UI reaches the API by service name.

## Think about
1. Why does the UI call `http://api:8000` inside compose but `http://localhost:8000` on your laptop?
2. What happens to a HITL run if the API container restarts mid-review?

Stuck? The reference code is in `../solutions/09_streamlit_ui.py`. Try for 15 minutes first.
