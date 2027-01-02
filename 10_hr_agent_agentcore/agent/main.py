"""The front door. AgentCore calls invoke() for every request.

Two actions, with a human in between:
    screen   PDFs in, scores out. Sends nothing.
    contact  the list HR approved in, Zoom meetings and emails out.

Both use yield, so the web page sees progress live:
    {"text": "Aarav: 100% match", "done": 1, "total": 5}     many of these
    {"result": ...} or {"error": ...}                        one of these, at the end
"""
import base64
from concurrent.futures import as_completed
from datetime import datetime, timedelta

from bedrock_agentcore.runtime import BedrockAgentCoreApp
from langchain_core.tracers.langchain import wait_for_all_tracers
from langsmith import traceable
from langsmith.utils import ContextThreadPoolExecutor

from step1_read_pdf import Job, Resume, is_suspicious, pdf_to_text, read_document
from step2_score import score
from step4_hr_agent import contact_candidate

app = BedrockAgentCoreApp()
SLOT = timedelta(minutes=30)


def hide_pdfs(inputs: dict) -> dict:
    """Send only the file names to LangSmith, not the whole PDFs."""
    payload = inputs["payload"]
    return {"files": [f["name"] for f in payload["resumes"]]}


# @traceable puts all the LLM calls of one request under one title in LangSmith.
@traceable(name="screen resumes", process_inputs=hide_pdfs)
def screen(payload: dict):
    total = len(payload["resumes"])
    yield {"text": "Reading the job description", "done": 0, "total": total}
    job = read_document(pdf_to_text(base64.b64decode(payload["job_pdf"])), Job)
    yield {"text": f"Job: {job['title']}, {len(job['required_skills'])} required skills", "done": 0, "total": total}

    def screen_one(file: dict) -> dict:
        try:
            text = pdf_to_text(base64.b64decode(file["pdf"]))
            resume = read_document(text, Resume)
            row = {"file": file["name"], **resume, **score(job["required_skills"], resume["skills"]), "note": ""}
            # The AI can misread or invent an address, so Python looks for it in the PDF text.
            if not resume["email"] or resume["email"].lower() not in text.lower():
                row.update(decision="review", note="This email is not in the resume text. Please check it.")
            if is_suspicious(text):
                row.update(decision="review", note="Text in this resume talks to the AI. Please check it.")
            return row
        except Exception as error:  # one broken PDF must not stop the others
            return {"file": file["name"], "name": "", "email": "", "experience_years": 0, "skills": [], "matched": [], "missing": [],
                    "match_percent": 0, "decision": "review", "note": f"Could not read: {error}"}

    # The LangSmith pool keeps the parallel calls under the same title.
    with ContextThreadPoolExecutor(max_workers=5) as pool:
        jobs = [pool.submit(screen_one, file) for file in payload["resumes"]]
        for done, finished in enumerate(as_completed(jobs), start=1):
            row = finished.result()
            text = f"{row['name'] or row['file']}: {row['match_percent']}% match, {row['decision']}"
            yield {"text": text, "done": done, "total": total}

    yield {"result": {"job": job, "candidates": [j.result() for j in jobs]}}


@traceable(name="contact candidates")
def contact(payload: dict):
    people = payload["candidates"]
    start = datetime.fromisoformat(payload["first_slot"])
    end = datetime.fromisoformat(payload["last_slot_end"])

    # Check everything BEFORE the first email goes out.
    if any(p["decision"] not in ("selected", "rejected") for p in people):
        raise ValueError("Some candidates are still in review. HR must decide first.")
    if any("@" not in p["email"] for p in people):
        raise ValueError("A candidate has no email address.")
    if start + SLOT * sum(p["decision"] == "selected" for p in people) > end:
        raise ValueError("Not enough 30-minute slots for all selected candidates.")

    results = []
    for person in people:
        slot = start if person["decision"] == "selected" else None
        for item in contact_candidate(payload["job_title"], person, slot):
            if isinstance(item, str):  # a text is progress, a dict is the result
                yield {"text": item, "done": len(results), "total": len(people)}
            else:
                results.append(item)
        if slot:
            start += SLOT
    yield {"result": results}


@app.entrypoint
def invoke(payload: dict):
    actions = {"screen": screen, "contact": contact}
    try:
        yield from actions[payload["action"]](payload)
    except Exception as error:
        yield {"error": f"{type(error).__name__}: {error}"}
    finally:
        wait_for_all_tracers()  # send the traces before AgentCore can pause this machine


if __name__ == "__main__":
    app.run()  # starts a server on port 8080
