"""
Step 05 - Wrap the slow work in a background job with polling.

Maps to: 10_hr_agent_agentcore/agent/main.py -> screen(), which sends live progress with yield instead of polling

Why: parsing PDFs with an LLM takes many seconds. The HTTP request must return at once with a
job_id, and the client asks "done yet?" until it is.

Run the server:
    uv run uvicorn 05_job_api:app --reload --port 8000     (then open http://localhost:8000/docs)
Run the self-check:
    uv run python 05_job_api.py
"""
import asyncio
import sys
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.samples import load_sample_payload

app = FastAPI(title="Step 05 - job API")


@dataclass
class JobState:
    status: str = "running"  # running | completed | failed
    logs: list[str] = field(default_factory=list)
    result: dict[str, Any] | None = None
    error: str | None = None


JOBS: dict[str, JobState] = {}


async def run_job(job_id: str, jd_bytes: bytes, resumes: list[tuple[str, bytes]]) -> None:
    """Pretend pipeline: sleeps like an LLM would, then returns the sample payload."""
    # TODO 1: state = JOBS[job_id]. In a try block: log "Parsing JD", await asyncio.sleep(1), then for
    #         each resume log its filename and sleep 0.5. Set state.result = load_sample_payload(),
    #         state.status = "completed", log "Job completed.".
    #         In except: status = "failed", error = str(exc), log it.
    # >>> SOLUTION
    state = JOBS[job_id]
    try:
        state.logs.append("Parsing JD")
        await asyncio.sleep(1)
        for name, _ in resumes:
            state.logs.append(f"Parsing {name}")
            await asyncio.sleep(0.5)
        state.result = load_sample_payload()
        state.status = "completed"
        state.logs.append("Job completed.")
    except Exception as exc:
        state.status = "failed"
        state.error = str(exc)
        state.logs.append(f"Job failed: {exc}")
    # <<< SOLUTION


@app.post("/v1/jobs")
async def create_job(jd_pdf: UploadFile = File(...), resumes: list[UploadFile] = File(...)) -> dict:
    # TODO 2: 400 if jd_pdf or any resume filename does not end with .pdf (case-insensitive).
    #         Make a uuid job_id, store JobState in JOBS with a first log line, read the upload bytes,
    #         start run_job with asyncio.create_task (do NOT await it), and return
    #         {"job_id": ..., "status": "running"}.
    # >>> SOLUTION
    files = [jd_pdf, *resumes]
    if any(not (f.filename or "").lower().endswith(".pdf") for f in files):
        raise HTTPException(status_code=400, detail="All uploads must be PDF files.")
    job_id = str(uuid.uuid4())
    JOBS[job_id] = JobState(logs=[f"Job started with {len(resumes)} resume(s)."])
    jd_bytes = await jd_pdf.read()
    blobs = [(r.filename or "resume.pdf", await r.read()) for r in resumes]
    asyncio.create_task(run_job(job_id, jd_bytes, blobs))
    return {"job_id": job_id, "status": "running"}
    # <<< SOLUTION


@app.get("/v1/jobs/{job_id}/status")
async def job_status(job_id: str) -> dict:
    # TODO 3: 404 for an unknown id. Return job_id, status, the last 20 log lines, and error.
    # >>> SOLUTION
    state = JOBS.get(job_id)
    if not state:
        raise HTTPException(status_code=404, detail="Unknown job_id.")
    return {"job_id": job_id, "status": state.status, "logs": state.logs[-20:], "error": state.error}
    # <<< SOLUTION


@app.get("/v1/jobs/{job_id}/result")
async def job_result(job_id: str) -> dict:
    # TODO 3b: same 404, return job_id, status, result, error.
    # >>> SOLUTION
    state = JOBS.get(job_id)
    if not state:
        raise HTTPException(status_code=404, detail="Unknown job_id.")
    return {"job_id": job_id, "status": state.status, "result": state.result, "error": state.error}
    # <<< SOLUTION


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


# ---- self-check (leave as is) ----
if __name__ == "__main__":
    from fastapi.testclient import TestClient

    from common.samples import JD_PDF, RESUME_PDFS

    with TestClient(app) as client:  # "with" keeps the event loop alive for background tasks
        bad = client.post("/v1/jobs", files=[("jd_pdf", ("jd.txt", b"x")), ("resumes", ("r.pdf", b"x"))])
        assert bad.status_code == 400, bad.text
        assert client.get("/v1/jobs/nope/status").status_code == 404

        files = [("jd_pdf", ("jd.pdf", JD_PDF.read_bytes()))]
        files += [("resumes", (p.name, p.read_bytes())) for p in RESUME_PDFS]
        created = client.post("/v1/jobs", files=files)
        assert created.status_code == 200, created.text
        job_id = created.json()["job_id"]
        assert created.json()["status"] == "running"

        for _ in range(30):
            st = client.get(f"/v1/jobs/{job_id}/status").json()
            print(st["status"], st["logs"][-1])
            if st["status"] != "running":
                break
            time.sleep(0.5)
        assert st["status"] == "completed"
        res = client.get(f"/v1/jobs/{job_id}/result").json()
        assert len(res["result"]["candidates_input"]) >= 1
    print("\nStep 05 OK")
