# Learning path to `10_hr_agent_agentcore`

## Problem statement

An HR team posts one job and receives a pile of resumes. Today someone has to:
1. read the job description and every resume,
2. work out who has the required skills,
3. email the good ones an interview time with a meeting link,
4. email everyone else a polite rejection,
5. decide by hand about the borderline people.

That is slow, repetitive and easy to get wrong (wrong time, a forgotten rejection, a missed borderline case).

**What the project automates:** you upload 1 job description PDF and N resume PDFs, pick an interview window (for example 14:00 to 18:00 IST), and the system does the rest.

| | |
|---|---|
| **Input** | 1 JD PDF, N resume PDFs, an interview window |
| **Output** | Every candidate gets the right email. Selected ones also get their own 30-minute slot and a Zoom link. |
| **Rule** | Match % = share of the job's required skills the candidate has. 80% or more is selected, 50% or less is rejected, anything in between needs a human. |

**Example with the sample data in this folder** (job needs `python, docker, kubernetes, mlflow, amazon bedrock`):

| Candidate | Skills they have | Match | Outcome |
|---|---|---|---|
| Aarav | all 5 | 100% | invite, 14:00 to 14:30 |
| Meera | 4 of 5 | 80% | invite, 14:30 to 15:00 |
| Neha | 3 of 5 | 60% | borderline: HR approves or rejects |
| Rohan | 1 of 5 | 20% | rejection email |

**Where the AI is used, and where it is not**
- LLM reads messy PDF text and returns structured JSON (steps 03, 04).
- Plain code scores, buckets and schedules, because those need to be exact and repeatable (steps 01, 06, 08).
- An LLM agent calls tools (Zoom, email) to carry out the actions (step 07).
- A human decides the borderline cases (step 08).

Why build it in pieces? The finished project uses LangGraph, Bedrock and AgentCore, and they hide a lot of work. Here you build the same ideas by hand first, one small piece at a time.

## How this folder works

Ten small steps. Each one builds one piece of the real HR project by hand. The names and some tools are different, but the rules are the same, so by step 10 you can follow the real code.

Each step has a script with `TODO`s, a self-check at the bottom, a README with a diagram, and reference code in `solutions/`.

## The goal

```mermaid
flowchart LR
    PDF["JD + resume PDFs"] --> S1["Stage 1<br/>PDF to JSON<br/>(steps 02-05)"]
    S1 --> S2["Stage 2<br/>score (01)<br/>decide (08)"]
    S2 --> S3["Act<br/>slots + emails (06)<br/>agent + tools (07)"]
    S3 --> UI["Streamlit + Docker (09)"]
    S3 --> INT["Brevo, Zoom, tracing (10)"]
```

## Steps

| # | Folder | You build | Real file it maps to | Needs |
|---|---|---|---|---|
| 01 | [01_skill_scoring](01_skill_scoring) | skill matching and the 3 buckets | `agent/step2_score.py` | nothing |
| 02 | [02_pdf_to_text](02_pdf_to_text) | PDF bytes to text | `pdf_to_text` in `agent/step1_read_pdf.py` | nothing |
| 03 | [03_llm_json_extraction](03_llm_json_extraction) | prompt + forgiving JSON parser | `read_document` in `agent/step1_read_pdf.py` | Groq key (live part) |
| 04 | [04_pdf_to_payload](04_pdf_to_payload) | skill cleanup + parallel payload build | `screen` in `agent/main.py` | Groq key (`--live`) |
| 05 | [05_job_api](05_job_api) | background job + polling API | `screen` in `agent/main.py` (live progress instead of polling) | nothing |
| 06 | [06_slots_and_emails](06_slots_and_emails) | interview slots, email text, dry-run send | `contact` in `agent/main.py`, `agent/step4_hr_agent.py` | nothing |
| 07 | [07_tool_calling_agent](07_tool_calling_agent) | tool-calling loop for one candidate | `agent/step4_hr_agent.py` | Groq key (`--live`) |
| 08 | [08_oneshot_and_hitl](08_oneshot_and_hitl) | one-shot and HITL endpoints | `agent/main.py` and `app.py` | nothing |
| 09 | [09_streamlit_ui](09_streamlit_ui) | UI with session state, plus Docker | `app.py`, `Dockerfile` | steps 05, 08 |
| 10 | [10_real_integrations](10_real_integrations) | real Brevo, Zoom, LangSmith | `agent/step3_zoom_and_email.py`, `agent/settings.py` | optional keys |

Each step is roughly 30 to 60 minutes. Steps 01, 02, 05, 06, 08 need no API key at all.

## Setup

```bash
cd 08_hr_project_stepwise_learning
uv sync
copy .env.example .env      # add GROQ_API_KEY from console.groq.com for steps 03, 04, 07
```
Run every exercise from inside its own folder (`cd 01_skill_scoring`, then `uv run python 01_skill_scoring.py`). Sample PDFs come from `10_hr_agent_agentcore/samples_practice`, so keep both folders next to each other.

## How to work through a step
1. Read the step README (goal, diagram).
2. Fill in the `TODO`s in the `.py` file.
3. Run it until it prints `Step NN OK`.
4. Answer the questions in your head or in a notes file.
5. Only then look at `solutions/NN_*.py`, and tick the box in [TODO.md](TODO.md).

`common/` holds ready-made helpers (sample JSON, Groq helper, a copy of the step 01 scoring, a dry-run action stub). They are not exercises.

## Last step: read the real project
After step 10, open `10_hr_agent_agentcore` and check you can explain each file. The checklist is in [TODO.md](TODO.md).

| Here, by hand | In the real project |
|---|---|
| Groq | Amazon Bedrock |
| Your own JSON parser | `with_structured_output` |
| Your own tool loop | LangGraph |
| FastAPI, job id and polling | AgentCore with live progress |
| HR decides the borderline people | HR can change and must confirm every decision |
| No check for tricks in a resume | Hidden text for the AI, or an address that is not in the PDF, goes to HR for review |
