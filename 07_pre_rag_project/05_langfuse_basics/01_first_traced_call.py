"""
Exercise 1 — your first traced LLM call.

Scenario: you're about to call Groq to answer a simple question. Before
you do, wrap the call in a single Langfuse span so it shows up as a
trace in the dashboard, with the question as input and the answer as
output.

This is deliberately the smallest possible version of the pattern —
one span, one call — before exercise 2 adds nesting.

Run:
    uv run python 01_first_traced_call.py

Then open your Langfuse project dashboard (cloud.langfuse.com, or your
self-hosted URL) -> Traces. You should see one trace named "answer_question"
with your question as input and Groq's answer as output.
"""
import os

from dotenv import load_dotenv
from openai import OpenAI

from tracer import tracer

load_dotenv()

_groq = OpenAI(api_key=os.environ["GROQ_API_KEY"], base_url="https://api.groq.com/openai/v1")
_MODEL = "llama-3.1-8b-instant"


def answer_question(question: str) -> str:
    # TODO: wrap the block below in `with tracer.span("answer_question", question=question) as span:`
    # so everything inside is captured under one span called "answer_question",
    # with `question` recorded as part of the span's input.
    #
    # response = _groq.chat.completions.create(
    #     model=_MODEL,
    #     max_tokens=100,
    #     messages=[{"role": "user", "content": question}],
    # )
    # answer = response.choices[0].message.content
    #
    # TODO: after getting `answer`, call `span.set_attribute("output_answer", answer)`
    # so the answer lands in Langfuse's dedicated `output` field (not metadata) —
    # remember the "output_" prefix is what routes it there, see tracer.py.
    #
    # return answer
    raise NotImplementedError("fill in the TODOs above")


if __name__ == "__main__":
    result = answer_question("What is the capital of France, in one word?")
    print(f"Answer: {result}")

    # Short-lived script — flush so the last batch of spans isn't lost
    # before the process exits.
    tracer.flush()
    print("\nCheck your Langfuse dashboard's Traces tab for a trace named 'answer_question'.")


# --- Reflection ---------------------------------------------------------
# 1. If you only used print() statements instead of a span, how would you
#    reconstruct which exact question/answer pair a slow or wrong response
#    came from, once you're running dozens of requests a minute?
# 2. What's the cost of adding this tracing layer to every request — is
#    there a scenario where you'd want to disable it (hint: think about a
#    low-latency production hot path, or a request rate that would flood
#    your Langfuse project)?
# 3. The span's `input` here is just the raw question string. What would
#    you want to also capture as input if this were a production RAG call
#    instead (e.g. model name, temperature, retrieved context)? Why does
#    that extra context matter when debugging a bad answer later?
