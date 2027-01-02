"""
Step 03 - Ask an LLM for strict JSON and survive messy replies.

Maps to: 10_hr_agent_agentcore/agent/step1_read_pdf.py -> read_document()
The real project calls Amazon Bedrock and lets with_structured_output() do the parsing. Here we use
Groq (free key) and parse by hand, so you see what that one line does for you.

Run (the parser tests need no key; the live call needs GROQ_API_KEY in .env):
    uv run python 03_llm_json_extraction.py
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.llm import JD_SCHEMA, RESUME_SCHEMA, get_llm, have_groq_key
from common.samples import JD_PDF, RESUME_PDFS


def _parse_json_or_fail(text: str) -> dict:
    """LLMs often wrap JSON in prose or ``` fences. Be forgiving, but fail loudly if there is no JSON."""
    # TODO 1: try in this order, return the first that works:
    #   a) json.loads(text)
    #   b) a ```json ... ``` fenced block (regex with re.S)
    #   c) the slice from the first "{" to the last "}"
    #   If text is empty or nothing parses, raise ValueError.
    # >>> SOLUTION
    if not text:
        raise ValueError("LLM returned empty response.")
    try:
        return json.loads(text)
    except Exception:
        pass
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, flags=re.S)
    if m:
        return json.loads(m.group(1))
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        return json.loads(text[start : end + 1])
    raise ValueError("LLM output is not valid JSON.")
    # <<< SOLUTION


def build_user_prompt(schema: str, text: str) -> str:
    """The user message: the exact schema we want, then the document text."""
    # TODO 2: return a prompt that says "Return JSON with exactly this schema:" + schema,
    #         followed by "Text:" and the document text.
    # >>> SOLUTION
    return f"Return JSON with exactly this schema:\n{schema}\n\nText:\n{text}"
    # <<< SOLUTION


def extract_json(system_prompt: str, user_prompt: str) -> dict:
    """One LLM call -> parsed dict."""
    # TODO 3: llm = get_llm(); call llm.invoke([("system", ...), ("human", ...)]);
    #         take .content and pass it through _parse_json_or_fail.
    # >>> SOLUTION
    reply = get_llm().invoke([("system", system_prompt), ("human", user_prompt)]).content
    return _parse_json_or_fail(reply)
    # <<< SOLUTION


# ---- self-check (leave as is) ----
if __name__ == "__main__":
    assert _parse_json_or_fail('{"a": 1}') == {"a": 1}
    assert _parse_json_or_fail('```json\n{"a": 1}\n```') == {"a": 1}
    assert _parse_json_or_fail('Sure! Here it is: {"a": 1} Hope that helps.') == {"a": 1}
    for bad in ["", "no json here"]:
        try:
            _parse_json_or_fail(bad)
        except (ValueError, json.JSONDecodeError):
            pass
        else:
            raise AssertionError(f"should have failed on {bad!r}")
    assert "Text:\nhello" in build_user_prompt(JD_SCHEMA, "hello")
    print("Parser OK (offline part)")

    if not have_groq_key():
        print("No GROQ_API_KEY, skipping the live part. Add it to .env to finish this step.")
        sys.exit(0)

    from pypdf import PdfReader

    def read(p):
        return "\n".join((pg.extract_text() or "") for pg in PdfReader(p).pages)

    system = "Extract the document into strict JSON only. No commentary."
    jd = extract_json(system, build_user_prompt(JD_SCHEMA, read(JD_PDF)))
    print(json.dumps(jd, indent=2))
    assert jd["required_skills"], "no skills extracted"
    resume = extract_json(system, build_user_prompt(RESUME_SCHEMA, read(RESUME_PDFS[0])))
    print(json.dumps(resume, indent=2))
    assert resume["email"], "no email extracted"
    print("\nStep 03 OK")
