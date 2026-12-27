"""
Exercise 3 — score a past trace from a separate, later call.

Scenario: this is the exact shape of the capstone's feedback flow. A user
asks a question (call #1, creates a trace) and gets an answer displayed
in the UI with thumbs-up/down buttons. Some time later — a different HTTP
request entirely, maybe seconds or minutes after the original call
finished — the user clicks thumbs-down. That second request has NO
access to the original span/context object; all it has is the trace_id
that was returned/displayed alongside the answer. `tracer.score()` is
built exactly for this: attach a rating to a trace purely by ID.

This script simulates that as two separate function calls in the same
process (in the real app they'd be two separate HTTP requests, possibly
hours apart) — the point is that `record_feedback()` does NOT reuse
anything from `ask_question()`'s span, only the trace_id string.

Run:
    uv run python 03_score_a_past_trace.py
"""
import os

from dotenv import load_dotenv
from openai import OpenAI

from tracer import tracer

load_dotenv()

_groq = OpenAI(api_key=os.environ["GROQ_API_KEY"], base_url="https://api.groq.com/openai/v1")
_MODEL = "llama-3.1-8b-instant"


def ask_question(question: str) -> tuple[str, str]:
    """Call #1. Returns (answer, trace_id) — imagine trace_id gets stored
    alongside the answer wherever the UI keeps chat history, so a later,
    unrelated request can reference it."""
    # TODO: open a span named "ask_question" with `question=question` as input.
    # Inside it:
    #   - call the LLM and get `answer`
    #   - span.set_attribute("output_answer", answer)
    #   - capture `span.trace_id` into a local variable BEFORE the `with`
    #     block closes (the span object isn't usable after exit, but the
    #     trace_id string is fine to keep around)
    # Return (answer, trace_id).
    raise NotImplementedError("fill in the TODO above")


def record_feedback(trace_id: str, thumbs_up: bool, comment: str | None = None) -> None:
    """Call #2 — a SEPARATE, later call. Notice this function takes only
    a trace_id string, nothing from ask_question()'s span. That's the
    whole point: by the time a user clicks thumbs-down, the original
    request that created the trace is long gone."""
    # TODO: call tracer.score(trace_id, name="user_feedback", value=1.0 if thumbs_up else 0.0, comment=comment)
    raise NotImplementedError("fill in the TODO above")


if __name__ == "__main__":
    answer, trace_id = ask_question("Name one moon of Jupiter.")
    print(f"Answer: {answer}")
    print(f"Trace ID (imagine this gets stored with the chat message): {trace_id}")

    tracer.flush()

    # Simulates a later, unrelated request — e.g. the user clicking
    # thumbs-down on this answer after reading it.
    print("\n...(imagine time passes, this is now a totally separate request)...\n")
    record_feedback(trace_id, thumbs_up=False, comment="Wanted a more famous moon, like Europa.")

    tracer.flush()
    print(f"Recorded feedback against trace {trace_id}.")
    print("Check the dashboard: open that trace and look for a score named 'user_feedback'.")


# --- Reflection ---------------------------------------------------------
# 1. record_feedback() never touches the span or client objects created
#    inside ask_question() — only a trace_id string crosses that boundary.
#    Why does that matter for a real web app, where the request that
#    creates a trace and the request that scores it run in completely
#    different HTTP handlers (maybe even different server processes)?
# 2. What's the minimum piece of state your OWN application needs to
#    persist (e.g. in a database row) to make this pattern work days
#    later, after the original process has long since exited?
# 3. Could you build "attach a rating to a specific past LLM call" without
#    a tracing tool, just using your own database? What would you have to
#    build yourself that Langfuse's dashboard/trace_id gives you for free?
