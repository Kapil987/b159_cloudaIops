"""Ready-made Groq helper used from step 04 onward.

Step 03 is where you write this yourself. Once your own version works, you can
swap it in here if you want, but nothing depends on that.
"""
import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

JD_SCHEMA = """{
  "job_id": "JOB-001", "title": "", "required_skills": [], "min_experience": 0,
  "max_budget": 0, "location": "",
  "match_thresholds": {"shortlist_min_percent": 80, "reject_max_percent": 50}
}"""
RESUME_SCHEMA = """{
  "candidate_id": "", "name": "", "email": "", "skills": [],
  "experience_years": 0, "salary_expectation": 0, "work_authorized": true
}"""


def have_groq_key() -> bool:
    return bool(os.getenv("GROQ_API_KEY"))


def get_llm():
    from langchain_groq import ChatGroq

    if not have_groq_key():
        raise RuntimeError("GROQ_API_KEY is missing. Copy .env.example to .env and fill it in.")
    return ChatGroq(model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"), temperature=0)


def extract_with_groq(kind: str, text: str) -> dict:
    """kind is 'jd' or 'resume'. Returns the parsed JSON dict."""
    schema = JD_SCHEMA if kind == "jd" else RESUME_SCHEMA
    reply = get_llm().invoke(
        [
            ("system", "Extract the document into strict JSON only. No commentary."),
            ("human", f"Return JSON with exactly this schema:\n{schema}\n\nText:\n{text}"),
        ]
    ).content
    match = re.search(r"\{.*\}", reply, flags=re.S)
    return json.loads(match.group(0) if match else reply)
