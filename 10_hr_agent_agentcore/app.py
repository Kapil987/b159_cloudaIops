"""The HR screen.

    uv run streamlit run app.py

It talks to the agent on your laptop, or to AgentCore after you run deploy.py.
"""
import base64
import json
import uuid
from datetime import date, datetime, time, timedelta
from pathlib import Path

import boto3
import requests
import streamlit as st
from agent.step2_score import REJECT_TO, SELECT_FROM, decide
from botocore.config import Config
from ui_style import (
    COLORS,
    show_agent,
    show_header,
    show_score,
    show_steps,
    show_table,
    show_tiles,
)

ARN_FILE = Path(__file__).parent / "agent_arn.txt"  # written by deploy.py


def call_agent(payload: dict, use_cloud: bool):
    """Yields the events of the agent, one by one, as they happen."""
    if use_cloud:
        arn = ARN_FILE.read_text().strip()
        client = boto3.client(
            "bedrock-agentcore",
            region_name=arn.split(":")[3],
            # No automatic retry. A retry could send every email twice.
            config=Config(read_timeout=900, retries={"total_max_attempts": 1}),
        )
        response = client.invoke_agent_runtime(
            agentRuntimeArn=arn,
            runtimeSessionId=st.session_state.session_id,
            payload=json.dumps(payload).encode(),
        )
        lines = response["response"].iter_lines(chunk_size=1)  # 1 = do not wait, show it now
    else:
        response = requests.post("http://localhost:8080/invocations", json=payload, stream=True, timeout=900)
        response.raise_for_status()
        lines = response.iter_lines(chunk_size=1)

    for line in lines:
        if line.startswith(b"data: "):  # every event looks like:  data: {...}
            yield json.loads(line[6:])


def to_base64(file) -> str:
    return base64.b64encode(file.getvalue()).decode()


st.set_page_config(page_title="HR Agent", page_icon="🧑‍💼", layout="wide")
state = st.session_state
state.setdefault("session_id", str(uuid.uuid4()))
state.setdefault("by_hand", set())  # decisions HR changed, the slider must not touch them
state.setdefault("round", 0)  # goes up with every new screening, so old choices are forgotten

with st.sidebar:
    places = ["My laptop"] + (["AgentCore"] if ARN_FILE.exists() else [])
    use_cloud = st.radio("Where does the agent run?", places, index=len(places) - 1) == "AgentCore"

show_header("Shortlist resumes, book Zoom interviews and email every candidate.")

STEPS = ["Input ready", "Read and score", "HR review", "Zoom and email", "Completed"]
steps_box, agent_box = st.empty(), st.empty()


def draw(mode: str, step: int, percent: int | None = None) -> None:
    show_steps(steps_box, STEPS, step)
    show_agent(agent_box, mode, STEPS[min(step, 4)], state.traces, percent)


def run_agent(payload: dict, step: int):
    """Runs one action and draws every event. Returns the final result."""
    state.traces = ["Task sent to the agent"]
    draw("working", step, 0)
    try:
        for event in call_agent(payload, use_cloud):
            if "error" in event:
                raise RuntimeError(event["error"])
            if "result" in event:
                return event["result"]
            state.traces.append(event["text"])
            draw("working", step, 100 * event["done"] // event["total"])
        raise RuntimeError("The agent stopped before it finished.")
    except Exception as error:
        state.traces.append(f"Stopped: {error}")
        draw("error", step)
        raise


state.setdefault("traces", ["Waiting for a job description and resumes"])
if "results" in state:
    draw("error" if any("error" in r for r in state.results) else "done", 5)
else:
    draw("ready", 2 if "screened" in state else 0)

# ---------- 1. Upload and screen ----------
with st.expander("Upload files", expanded="screened" not in state, icon=":material/upload_file:"):
    left, right = st.columns(2)
    job_pdf = left.file_uploader("Job description (PDF)", type="pdf")
    resumes = right.file_uploader("Resumes (PDF)", type="pdf", accept_multiple_files=True)

    if st.button("Screen resumes", type="primary", disabled=not (job_pdf and resumes)):
        payload = {
            "action": "screen",
            "job_pdf": to_base64(job_pdf),
            "resumes": [{"name": f.name, "pdf": to_base64(f)} for f in resumes],
        }
        try:
            state.screened = run_agent(payload, step=1)
            state.pop("results", None)
            state.sending = False
            state.round += 1
            state.traces.append("Finished. Now HR checks the list below")
            st.rerun()  # draw the page again with the new results
        except Exception as error:
            st.error(error)

if "screened" not in state:
    st.stop()

# ---------- 2. A person decides ----------
job = state.screened["job"]
already_done = "results" in state
st.subheader(job["title"])
st.caption("The score is only a suggestion. You can change any decision or email address.")
reject_to, select_from = st.slider(
    "Reject up to, select from (%)", 0, 100, (REJECT_TO, SELECT_FROM), step=5, disabled=already_done,
    help="Everything between the two limits goes to review. Decisions you changed by hand stay as they are.",
)
st.caption(f"{select_from}% or more: selected. {reject_to}% or less: rejected. In between: review.")
overview = st.container()  # filled below, after we know the decisions

people = []
for i, candidate in enumerate(state.screened["candidates"]):
    key = f"{state.round}-{i}"
    if key not in state.by_hand:
        # A resume with a warning always goes to a person, whatever the limits are.
        must_check = candidate["note"] or not job["required_skills"]
        state[f"decision-{key}"] = "review" if must_check else decide(candidate["match_percent"], select_from, reject_to)
    chosen = state[f"decision-{key}"] or "review"
    with st.container(border=True):
        show_score(candidate, COLORS[chosen])
        if candidate["note"]:
            st.warning(candidate["note"], icon=":material/warning:")
        left, right = st.columns(2, vertical_alignment="bottom")
        name = candidate["name"] or left.text_input("Name", key=f"name-{key}", disabled=already_done)
        email = left.text_input("Email", candidate["email"], key=f"email-{key}", disabled=already_done)
        decision = right.segmented_control(
            "Decision", ["selected", "review", "rejected"], key=f"decision-{key}",
            on_change=state.by_hand.add, args=(key,), disabled=already_done,
        )
    people.append({**candidate, "name": name, "email": email, "decision": decision or "review"})

count = {d: sum(p["decision"] == d for p in people) for d in COLORS}
with overview:
    show_tiles({"resumes": len(people), **count})
    show_table(sorted(people, key=lambda p: p["match_percent"], reverse=True))  # best match first

# ---------- 3. Book and email ----------
if not already_done:
    contact_box = st.empty()
    with contact_box.container():
        st.subheader("Contact candidates")
        col1, col2, col3 = st.columns(3)
        tomorrow = date.today() + timedelta(days=1)
        day = col1.date_input("Interview day", tomorrow, min_value=tomorrow)
        start = col2.time_input("First interview (IST)", time(14, 0))
        end = col3.time_input("Finish by (IST)", time(18, 0))

        if count["review"]:
            st.info(f"{count['review']} still in review. Choose selected or rejected for each of them first.")

        label = f"Book {count['selected']} interviews and send {len(people)} emails"
        clicked = st.button(label, type="primary", disabled=count["review"] > 0)

    if clicked and state.get("sending"):  # a second click must never email people twice
        st.error("The agent already started this. Check your sent emails, then screen the resumes again.")
    elif clicked:
        state.sending = True
        payload = {
            "action": "contact",
            "job_title": job["title"],
            "candidates": people,
            "first_slot": datetime.combine(day, start).isoformat(),
            "last_slot_end": datetime.combine(day, end).isoformat(),
        }
        # Move the panel down here, in place of the form, so you can see it.
        steps_box.empty()
        agent_box.empty()
        with contact_box.container():
            # Four boxes: two for us, two that cover the old button while the agent works.
            steps_box, agent_box, _, _ = [st.empty() for _ in range(4)]
        try:
            state.results = run_agent(payload, step=3)
            state.traces.append(f"Finished. {len(people)} candidates processed")
            st.rerun()  # draw the page again, now without the button
        except Exception as error:
            state.sending = False
            st.error(f"{error} Check your sent emails before you try again.")
    st.stop()

# ---------- Results ----------
st.subheader("What the agent did")
for r in state.results:
    email = r.get("email", {})
    icon = ":material/error:" if "error" in r else ":material/check_circle:"
    with st.expander(f"{r['name']}: {r['decision']}, email {email.get('status', 'not sent')}", icon=icon):
        if "error" in r:
            st.error(r["error"])
        if "zoom" in r:
            st.link_button(f"Open Zoom ({r['zoom']['status']})", r["zoom"]["join_url"])
        if email:
            st.caption(f"To: {email['to']}")
            st.text(r["body"])
