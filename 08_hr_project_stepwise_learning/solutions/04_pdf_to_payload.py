"""
Step 04 - Clean the skills and build the {"job_spec", "candidates_input"} payload.

Maps to: 10_hr_agent_agentcore/agent/main.py -> screen()

The LLM is injected as a function (ask_llm), so you can test with a fake one and no key.

Run:
    uv run python 04_pdf_to_payload.py          # offline test
    uv run python 04_pdf_to_payload.py --live   # real PDFs + Groq, writes payload.json
"""
import asyncio
import json
import re
import sys
from pathlib import Path
from collections.abc import Callable
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

SKIP_HEADINGS = {"skills", "mlops & devops", "generative ai & llms", "cloud platforms (aws)",
                 "programming & frameworks", "tools & ides"}


def normalize_skills(raw: Any) -> list[str]:
    """Messy LLM skill lines -> clean, lowercase, de-duplicated list (order kept)."""
    # TODO 1: for each item (skip if raw is not a list):
    #   - strip a leading "Heading: " (regex  ^[A-Za-z0-9\s&()/+-]+:\s*(.+)$  and keep group 1)
    #   - split on , | ;   then split each part on "/"
    #   - remove (...) text and a leading "-" or "•"
    #   - lowercase; drop empties, drop anything in SKIP_HEADINGS or ending with ":"
    #   Finally remove duplicates but keep the first-seen order.
    # >>> SOLUTION
    if not isinstance(raw, list):
        return []
    out: list[str] = []
    for item in raw:
        text = str(item).strip()
        m = re.match(r"^[A-Za-z0-9\s&()/+-]+:\s*(.+)$", text)
        if m:
            text = m.group(1).strip()
        for part in re.split(r"[,|;]+", text):
            for sp in (x.strip() for x in part.split("/")):
                token = re.sub(r"\(.*?\)", "", sp).strip()
                token = re.sub(r"^[\-•]\s*", "", token).strip().lower()
                if token and token not in SKIP_HEADINGS and not token.endswith(":"):
                    out.append(token)
    return list(dict.fromkeys(out))
    # <<< SOLUTION


async def build_payload(
    jd_text: str,
    resume_texts: list[str],
    ask_llm: Callable[[str, str], dict],
    max_parallel: int = 5,
) -> dict:
    """ask_llm(kind, text) -> dict, where kind is "jd" or "resume"."""
    # TODO 2: parse the JD once. Parse every resume with at most `max_parallel` running at the same
    #         time (asyncio.Semaphore + asyncio.gather; ask_llm is blocking so call it with
    #         asyncio.to_thread). Run normalize_skills on each candidate's "skills".
    #         Return {"job_spec": jd, "candidates_input": [...]} keeping resume order.
    # >>> SOLUTION
    jd = await asyncio.to_thread(ask_llm, "jd", jd_text)
    sem = asyncio.Semaphore(max_parallel)

    async def one(text: str) -> dict:
        async with sem:
            data = await asyncio.to_thread(ask_llm, "resume", text)
            data["skills"] = normalize_skills(data.get("skills", []))
            return data

    candidates = await asyncio.gather(*[one(t) for t in resume_texts])
    return {"job_spec": jd, "candidates_input": list(candidates)}
    # <<< SOLUTION


# ---- self-check (leave as is) ----
if __name__ == "__main__":
    messy = ["Cloud Platforms (AWS): Amazon SageMaker, AWS Lambda", "MLOps & DevOps",
             "Git/GitHub", "• Docker", "Python", "python"]
    got = normalize_skills(messy)
    print(got)
    assert got == ["amazon sagemaker", "aws lambda", "git", "github", "docker", "python"]
    assert normalize_skills("not a list") == []

    def fake_llm(kind: str, text: str) -> dict:
        if kind == "jd":
            return {"job_id": "JOB-X", "required_skills": ["python"]}
        return {"candidate_id": text, "skills": ["Tools: Python/Git", "Docker"]}

    out = asyncio.run(build_payload("jd text", ["r1", "r2", "r3"], fake_llm))
    assert out["job_spec"]["job_id"] == "JOB-X"
    assert [c["candidate_id"] for c in out["candidates_input"]] == ["r1", "r2", "r3"]
    assert out["candidates_input"][0]["skills"] == ["python", "git", "docker"]
    print("Offline test OK")

    if "--live" in sys.argv:
        from pypdf import PdfReader
        from common.llm import extract_with_groq
        from common.samples import JD_PDF, RESUME_PDFS

        def read(p):
            return "\n".join((pg.extract_text() or "") for pg in PdfReader(p).pages)

        payload = asyncio.run(build_payload(read(JD_PDF), [read(p) for p in RESUME_PDFS], extract_with_groq))
        Path("payload.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"Wrote payload.json with {len(payload['candidates_input'])} candidates")
    print("\nStep 04 OK")
