"""
Exercise 4 (capstone-shaped) — reproduce the real pipeline's trace shape.

This is the exercise that most directly rehearses what you'll build in
38_rag_selfhosted_stack. That project's app/observability.py traces one
root span per request, `rag_query`, with four child spans nested inside
it, each representing one real pipeline stage:

    rag_query (root)
      -> guardrail_input     (checks the question is safe to answer)
      -> recall_memory       (pulls prior conversation context)
      -> agent_invoke        (the actual LLM call that answers)
      -> guardrail_output    (checks the answer is safe to return)

Here, guardrail_input / recall_memory / guardrail_output are simplified
to fake logic (no real Bedrock Guardrails or Zep call) — only
agent_invoke makes a real Groq call. The nesting/tracing shape is
identical to the real thing; only the stage bodies are simplified.

After building the pipeline, this exercise also has you score the
resulting trace, combining exercise 2's nesting with exercise 3's
score-by-trace-id pattern — exactly like the capstone's own
POST /feedback endpoint does against its rag_query traces.

Run:
    uv run python 04_mini_rag_pipeline.py
"""
import os

from dotenv import load_dotenv
from openai import OpenAI

from tracer import tracer

load_dotenv()

_groq = OpenAI(api_key=os.environ["GROQ_API_KEY"], base_url="https://api.groq.com/openai/v1")
_MODEL = "llama-3.1-8b-instant"

_BLOCKED_WORDS = {"hack", "exploit", "bypass"}


def guardrail_input(question: str) -> bool:
    """Fake input guardrail: blocks a question if it contains an
    obviously unsafe keyword. Returns True if the question is safe to
    proceed with."""
    return not any(word in question.lower() for word in _BLOCKED_WORDS)


def recall_memory(user_id: str) -> str:
    """Fake memory recall — a real implementation would call Zep/
    AgentCore Memory; here it's a hardcoded fact for demo purposes."""
    return f"{user_id} previously asked about astronomy topics."


def agent_invoke(question: str, memory_context: str) -> str:
    """The one real LLM call in this pipeline."""
    prompt = f"Context about this user: {memory_context}\n\nQuestion: {question}"
    response = _groq.chat.completions.create(
        model=_MODEL,
        max_tokens=150,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content


def guardrail_output(answer: str) -> bool:
    """Fake output guardrail: blocks the answer if it's suspiciously
    short (stands in for a real toxicity/PII check)."""
    return len(answer.strip()) > 5


def rag_query(user_id: str, question: str) -> tuple[str, str]:
    """Runs the full traced pipeline. Returns (answer, trace_id)."""
    # TODO: open the ROOT span: `with tracer.span("rag_query", user_id=user_id, question=question) as root:`
    # Then, INSIDE it, in order:
    #
    # 1. Child span "guardrail_input":
    #    with tracer.span("guardrail_input", question=question) as span:
    #        is_safe = guardrail_input(question)
    #        span.set_attribute("output_blocked", not is_safe)
    #    if not is_safe:
    #        root.set_attribute("output_answer", "Sorry, I can't help with that.")
    #        return "Sorry, I can't help with that.", root.trace_id
    #
    # 2. Child span "recall_memory":
    #    with tracer.span("recall_memory", user_id=user_id) as span:
    #        memory_context = recall_memory(user_id)
    #        span.set_attribute("output_memory_context", memory_context)
    #
    # 3. Child span "agent_invoke":
    #    with tracer.span("agent_invoke", question=question) as span:
    #        answer = agent_invoke(question, memory_context)
    #        span.set_attribute("output_answer", answer)
    #
    # 4. Child span "guardrail_output":
    #    with tracer.span("guardrail_output", answer=answer) as span:
    #        is_output_safe = guardrail_output(answer)
    #        span.set_attribute("output_blocked", not is_output_safe)
    #    if not is_output_safe:
    #        final = "Sorry, I can't share that answer."
    #    else:
    #        final = answer
    #
    # 5. Before returning: root.set_attribute("output_answer", final)
    #    return final, root.trace_id
    raise NotImplementedError("fill in the TODOs above")


if __name__ == "__main__":
    answer, trace_id = rag_query(user_id="user_123", question="What's the largest planet in our solar system?")
    print(f"Answer: {answer}")
    print(f"Trace ID: {trace_id}")

    # TODO: reusing exercise 3's pattern, attach a positive score to this
    # trace by ID (tracer.score(trace_id, name="user_feedback", value=1.0)),
    # simulating a thumbs-up on this answer.

    tracer.flush()
    print("\nCheck the dashboard: one 'rag_query' trace with 4 nested child spans and a score attached.")

    # Try this too: call rag_query() again with a question containing
    # "hack" and see the guardrail_input span record output_blocked=True,
    # with the pipeline short-circuiting before agent_invoke ever runs.


# --- Reflection ---------------------------------------------------------
# 1. guardrail_input can short-circuit the whole pipeline before
#    agent_invoke or guardrail_output ever run. Looking at a trace in the
#    dashboard where that happened, how would you tell at a glance that
#    the request was blocked EARLY versus blocked at the output stage?
#    Why does that distinction matter operationally (e.g. for cost — one
#    of those paths burns an LLM call and one doesn't)?
# 2. This mini pipeline traces every stage with equal weight. In the real
#    capstone, agent_invoke is a network call to an LLM gateway,
#    recall_memory is a network call to a memory service, and the two
#    guardrail stages are also network calls — but guardrail_input here
#    is a local keyword check. If you were optimizing for latency, which
#    span's duration would you actually look at first, and why might the
#    trace tree mislead you if you didn't know that ahead of time?
# 3. The real project's `approval_status`-style separation (two
#    independent tracking axes, covered in the Postgres exercises) has an
#    analog here: `guardrail_input`/`guardrail_output` are safety checks,
#    while `agent_invoke` is the actual work. Why keep those as separate
#    named spans instead of collapsing all four stages into one big
#    `rag_query` span with everything in its metadata?
