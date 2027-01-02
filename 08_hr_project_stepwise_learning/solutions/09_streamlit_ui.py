"""
Step 09 - A Streamlit front end for the whole flow.

Maps to: 10_hr_agent_agentcore/app.py

Needs the API running (see api_glue.py in this folder's step README), then:
    uv run streamlit run 09_streamlit_ui.py
"""
import os
import time

import requests
import streamlit as st

API = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(page_title="HR workflow", layout="wide")
st.title("HR workflow")
st.caption(f"API: {API}")

# st.session_state survives reruns (every click reruns the whole script). Set defaults once.
for key, default in {"payload": None, "run": None, "final": None}.items():
    st.session_state.setdefault(key, default)

# ---------- Stage 1: PDFs -> JSON ----------
st.header("1. PDFs to JSON")
jd = st.file_uploader("Job description PDF", type="pdf")
resumes = st.file_uploader("Resume PDFs", type="pdf", accept_multiple_files=True)

if st.button("Extract", disabled=not (jd and resumes)):
    # TODO 1: POST /v1/jobs with files=[("jd_pdf", (name, bytes, "application/pdf")), ("resumes", ...), ...].
    #         Then poll GET /v1/jobs/{id}/status every second (show st.status or a spinner) until it is not
    #         "running". On "completed" read /result, store result["result"] in st.session_state.payload.
    #         On "failed" show st.error with the error text.
    # >>> SOLUTION
    files = [("jd_pdf", (jd.name, jd.getvalue(), "application/pdf"))]
    files += [("resumes", (r.name, r.getvalue(), "application/pdf")) for r in resumes]
    job_id = requests.post(f"{API}/v1/jobs", files=files, timeout=60).json()["job_id"]
    with st.spinner("Parsing PDFs..."):
        while True:
            status = requests.get(f"{API}/v1/jobs/{job_id}/status", timeout=30).json()
            if status["status"] != "running":
                break
            time.sleep(1)
    if status["status"] == "completed":
        st.session_state.payload = requests.get(f"{API}/v1/jobs/{job_id}/result", timeout=30).json()["result"]
    else:
        st.error(status.get("error") or "Job failed")
    # <<< SOLUTION

if st.session_state.payload:
    with st.expander("Parsed JSON", expanded=False):
        st.json(st.session_state.payload)

# ---------- Stage 2: score + act ----------
st.header("2. Decide and notify")
c1, c2 = st.columns(2)
slot_start = c1.text_input("Slot start (IST)", "14:00")
slot_end = c2.text_input("Slot end (IST)", "18:00")
mode = st.radio("Mode", ["One-shot", "Human in the loop"], horizontal=True)
body = {"data": st.session_state.payload, "slot_start_ist": slot_start, "slot_end_ist": slot_end}

if st.button("Run", disabled=not st.session_state.payload):
    # TODO 2: One-shot -> POST /v1/next/oneshot, store the answer in st.session_state.final.
    #                     Status 409 means somebody needs a review: show its "detail" with st.error.
    #         HITL     -> POST /v1/next/hitl/start, store the answer in st.session_state.run (final = None).
    # >>> SOLUTION
    if mode == "One-shot":
        answer = requests.post(f"{API}/v1/next/oneshot", json=body, timeout=300)
        if answer.ok:
            st.session_state.final = answer.json()
        else:
            st.session_state.final = None
            st.error(f"{answer.json()['detail']} Use Human in the loop.")
        st.session_state.run = None
    else:
        st.session_state.run = requests.post(f"{API}/v1/next/hitl/start", json=body, timeout=60).json()
        st.session_state.final = None
    # <<< SOLUTION

run = st.session_state.run
if run:
    st.subheader("Manual review")
    st.write(f"{len(run['shortlisted'])} shortlisted, {len(run['rejected'])} below the limit")
    # TODO 3: for each candidate in run["manual_review"] show name + match_percent and two buttons
    #         (Approve / Reject). A click POSTs /v1/next/hitl/decision {run_id, candidate_id, decision}.
    #         Keep the returned "decisions" in run["decisions"]. Show the decision next to the name.
    #         Then a "Finalize" button, disabled until every manual candidate has a decision: POST /v1/next/hitl/finalize {run_id} -> st.session_state.final.
    # >>> SOLUTION
    decisions = run.setdefault("decisions", {})
    for cand in run["manual_review"]:
        a, b, c = st.columns([3, 1, 1])
        for col, decision in ((b, "approve"), (c, "reject")):
            if col.button(decision.title(), key=f"{cand['candidate_id']}-{decision}"):
                saved = requests.post(f"{API}/v1/next/hitl/decision", timeout=30, json={
                    "run_id": run["run_id"], "candidate_id": cand["candidate_id"], "decision": decision})
                saved.raise_for_status()
                decisions.update(saved.json()["decisions"])
        a.write(f"**{cand['name']}** ({cand['candidate_id']}), match {cand['match_percent']}%, "
                f"decision: {decisions.get(cand['candidate_id'], 'none yet')}")
    if st.button("Finalize", disabled=len(decisions) < len(run["manual_review"])):
        st.session_state.final = requests.post(f"{API}/v1/next/hitl/finalize", json={"run_id": run["run_id"]},
                                               timeout=300).json()
    # <<< SOLUTION

if st.session_state.final:
    final = st.session_state.final
    st.subheader("Result")
    st.json(final["summary"])
    st.dataframe(final["email_results"])
