"""
Step 08 - One-shot and human-in-the-loop (HITL) endpoints.

Maps to: 10_hr_agent_agentcore/agent/main.py -> screen() and contact(), and app.py

One-shot: score everyone and act at once, but refuse if anybody needs a manual review.
HITL:     score, STOP, let a human approve/reject the manual_review group, then act.

No borderline person is ever decided by code. The real project goes further: HR confirms every decision.

Acting on a candidate is a dry-run stub here (common/actions.py), so no LLM or keys are needed.

Run the server:
    uv run uvicorn 08_oneshot_and_hitl:app --reload --port 8000
Run the self-check:
    uv run python 08_oneshot_and_hitl.py
"""
import sys
import uuid
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, FastAPI, HTTPException
from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.actions import act_on_candidates
from common.scoring import prepare_scored_lists


class WorkflowInput(BaseModel):
    data: dict[str, Any]
    slot_start_ist: str
    slot_end_ist: str


class HitlDecisionRequest(BaseModel):
    run_id: str
    candidate_id: str
    decision: Literal["approve", "reject"]


class HitlFinalizeRequest(BaseModel):
    run_id: str


router = APIRouter(prefix="/v1/next")
HITL_RUNS: dict[str, dict[str, Any]] = {}  # in memory: lost on restart (see questions)


def summarize(job_spec: dict, rows: list[dict], results: list[dict]) -> dict:
    return {
        "summary": {
            "job_id": job_spec.get("job_id", ""),
            "selected_count": sum(1 for r in rows if r["final_decision"] == "selected"),
            "rejected_count": sum(1 for r in rows if r["final_decision"] == "rejected"),
        },
        "selected": [r for r in rows if r["final_decision"] == "selected"],
        "rejected": [r for r in rows if r["final_decision"] == "rejected"],
        "email_results": results,
    }


@router.post("/oneshot")
def run_oneshot(p: WorkflowInput) -> dict:
    # TODO 1: prepare_scored_lists(p.data). If "manual" is not empty, raise HTTPException 409 with the detail
    #         "Some candidates are still in review. HR must decide first." BEFORE acting on anyone.
    #         Otherwise "selected" rows get final_decision "selected", rejected ones get "rejected".
    #         Call act_on_candidates on all rows and return summarize(...).
    # >>> SOLUTION
    job_spec, selected, rejected, manual = prepare_scored_lists(p.data)
    if manual:
        raise HTTPException(status_code=409, detail="Some candidates are still in review. HR must decide first.")
    for r in selected:
        r["final_decision"] = "selected"
    for r in rejected:
        r["final_decision"] = "rejected"
    rows = selected + rejected
    return summarize(job_spec, rows, act_on_candidates(rows, p.slot_start_ist, p.slot_end_ist, job_spec))
    # <<< SOLUTION


@router.post("/hitl/start")
def start_hitl(p: WorkflowInput) -> dict:
    # TODO 2: score, make a run_id (uuid4 string), store everything needed to finish later in HITL_RUNS[run_id]
    #         (job_spec, slot times, the three lists, decisions={}), return
    #         {"run_id", "shortlisted", "rejected", "manual_review"}.
    # >>> SOLUTION
    job_spec, selected, rejected, manual = prepare_scored_lists(p.data)
    run_id = str(uuid.uuid4())
    HITL_RUNS[run_id] = {"job_spec": job_spec, "slot_start": p.slot_start_ist, "slot_end": p.slot_end_ist,
                         "selected": selected, "rejected": rejected, "manual": manual, "decisions": {}}
    return {"run_id": run_id, "shortlisted": selected, "rejected": rejected, "manual_review": manual}
    # <<< SOLUTION


@router.post("/hitl/decision")
def hitl_decision(p: HitlDecisionRequest) -> dict:
    # TODO 3: 404 if run_id is unknown. Save p.decision under p.candidate_id in run["decisions"].
    #         Return {"run_id", "saved": True, "decisions"}.
    # >>> SOLUTION
    run = HITL_RUNS.get(p.run_id)
    if not run:
        raise HTTPException(status_code=404, detail="run_id not found.")
    run["decisions"][p.candidate_id] = p.decision
    return {"run_id": p.run_id, "saved": True, "decisions": run["decisions"]}
    # <<< SOLUTION


@router.post("/hitl/finalize")
def hitl_finalize(p: HitlFinalizeRequest) -> dict:
    # TODO 4: 404 if unknown. 409 (same detail as in TODO 1) if a manual candidate has no decision yet.
    #         Work on COPIES of the lists. shortlisted -> selected, rejected -> rejected,
    #         manual: "approve" -> selected, "reject" -> rejected.
    #         Act on all rows and return summarize(...).
    # >>> SOLUTION
    run = HITL_RUNS.get(p.run_id)
    if not run:
        raise HTTPException(status_code=404, detail="run_id not found.")
    if any(r["candidate_id"] not in run["decisions"] for r in run["manual"]):
        raise HTTPException(status_code=409, detail="Some candidates are still in review. HR must decide first.")
    selected = [{**r, "final_decision": "selected"} for r in run["selected"]]
    rejected = [{**r, "final_decision": "rejected"} for r in run["rejected"]]
    manual = [{**r, "final_decision": "selected" if run["decisions"][r["candidate_id"]] == "approve" else "rejected"}
              for r in run["manual"]]
    rows = selected + manual + rejected
    return summarize(run["job_spec"], rows, act_on_candidates(rows, run["slot_start"], run["slot_end"], run["job_spec"]))
    # <<< SOLUTION


app = FastAPI(title="Step 08 - one-shot and HITL")
app.include_router(router)


# ---- self-check (leave as is) ----
if __name__ == "__main__":
    from fastapi.testclient import TestClient

    from common.samples import load_sample_payload

    c = TestClient(app)
    body = {"data": load_sample_payload(), "slot_start_ist": "14:00", "slot_end_ist": "18:00"}

    # Neha is borderline, so one-shot must refuse and send nothing
    assert c.post("/v1/next/oneshot", json=body).status_code == 409

    clear = load_sample_payload()
    clear["candidates_input"] = [x for x in clear["candidates_input"] if x["candidate_id"] != "CAND-102"]
    one = c.post("/v1/next/oneshot", json={**body, "data": clear}).json()
    assert one["summary"]["selected_count"] == 2 and one["summary"]["rejected_count"] == 1, one["summary"]

    start = c.post("/v1/next/hitl/start", json=body).json()
    assert [x["candidate_id"] for x in start["manual_review"]] == ["CAND-102"]
    rid = start["run_id"]

    # nobody decided yet: refuse. The code must not approve or reject a borderline person by itself
    assert c.post("/v1/next/hitl/finalize", json={"run_id": rid}).status_code == 409

    assert c.post("/v1/next/hitl/decision", json={"run_id": rid, "candidate_id": "CAND-102", "decision": "approve"}).json()["saved"]
    done = c.post("/v1/next/hitl/finalize", json={"run_id": rid}).json()
    assert done["summary"]["selected_count"] == 3
    assert c.post("/v1/next/hitl/decision", json={"run_id": "nope", "candidate_id": "x", "decision": "approve"}).status_code == 404
    assert c.post("/v1/next/hitl/decision", json={"run_id": rid, "candidate_id": "x", "decision": "maybe"}).status_code == 422
    print("\nStep 08 OK")
