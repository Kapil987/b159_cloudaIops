"""
Exercise 2 — swap the real model behind an alias, in GATEWAY config only.

Scenario: your team decides "bedrock/planner_model" (used for cheap,
fast classification-style calls in `38_rag_selfhosted_stack/app/
generation/llm.py`) should point at a smaller/cheaper model than it
currently does. In the real project this means editing
`bifrost-data/config.json`'s `providers.bedrock.keys[].aliases` — no
application code changes, no redeploy of the API container.

Your task, in THIS exercise:
1. Open `gateway.py` and find ALIAS_MAP. Note what
   "bedrock/planner_model" currently points to.
2. Change ONLY that one line in ALIAS_MAP to a DIFFERENT Groq model
   (e.g. swap between "openai/gpt-oss-20b" and
   "llama-3.1-8b-instant" — see console.groq.com/docs/models for
   other free-tier options). Save the file — uvicorn's --reload picks
   it up automatically, no restart needed.
3. Do NOT touch this file's call below. Run it before and after your
   ALIAS_MAP edit and confirm the ONLY thing that changes is which
   model answered (visible in the response, see TODO below) — not
   anything about how you called it.

Run (with gateway.py running, --reload, in another terminal):
    uv run python ex2_swap_the_model.py
"""
from openai import OpenAI

GATEWAY_URL = "http://localhost:8080/v1"
ALIAS = "bedrock/planner_model"


def ask_and_report_model(question: str) -> None:
    client = OpenAI(api_key="not-needed", base_url=GATEWAY_URL)

    response = client.chat.completions.create(
        model=ALIAS,
        max_tokens=100,
        messages=[{"role": "user", "content": question}],
    )

    # TODO: print response.choices[0].message.content (the answer) AND
    # response.model (the REAL underlying model name the gateway
    # actually used to answer — this is how you'll confirm your
    # ALIAS_MAP edit took effect, since your call above never named a
    # real model).
    raise NotImplementedError


if __name__ == "__main__":
    ask_and_report_model("Classify this as urgent or not-urgent: 'the printer is out of toner'.")
    print(f"\n(Called with model={ALIAS!r} — check gateway.py's ALIAS_MAP to see which real model that resolved to.)")


# --- Reflection ---------------------------------------------------------
# 1. You just changed which real model answers "bedrock/planner_model"
#    without touching a single line of application code. In
#    38_rag_selfhosted_stack, what file would you edit to do the exact
#    same thing for real (name it), and what file would you NOT need to
#    touch (app/generation/llm.py)?
# 2. A teammate asks: "why not just hardcode the real model name
#    directly in app/generation/llm.py, and grep-replace it whenever we
#    want to switch?" What breaks with that approach the moment TWO
#    different environments (staging vs. production) need to point the
#    same alias at two different real models simultaneously?
# 3. What's the disadvantage of this indirection — what new failure mode
#    exists here that wouldn't exist if the app called the real model
#    name directly? (Hint: what happens if ALIAS_MAP is missing an entry
#    the app code asks for — you'll see this in exercise 4.)
