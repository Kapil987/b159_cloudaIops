"""
Exercise 2 — nested parent/child spans for a tiny fake pipeline.

Scenario: real pipelines have multiple stages, and you want to see each
stage's own inputs/outputs in the trace tree, not just one flat span for
the whole request. This exercise builds a 3-stage fake pipeline:

    clean_input -> call_llm -> format_output

all nested under one root span called "pipeline_run", mirroring how the
capstone project nests `guardrail_input` / `recall_memory` /
`agent_invoke` / `guardrail_output` under its `rag_query` root span.

Run:
    uv run python 02_nested_pipeline.py

Then check the dashboard: you should see ONE trace named "pipeline_run"
that expands into 3 child spans, each with its own input/output.
"""
import os

from dotenv import load_dotenv
from openai import OpenAI

from tracer import tracer

load_dotenv()

_groq = OpenAI(api_key=os.environ["GROQ_API_KEY"], base_url="https://api.groq.com/openai/v1")
_MODEL = "llama-3.1-8b-instant"


def clean_input(raw_text: str) -> str:
    """Stage 1: trivial cleanup (strip whitespace, collapse case) —
    stands in for a real preprocessing step."""
    return raw_text.strip()


def call_llm(cleaned_text: str) -> str:
    """Stage 2: the actual LLM call."""
    response = _groq.chat.completions.create(
        model=_MODEL,
        max_tokens=100,
        messages=[{"role": "user", "content": cleaned_text}],
    )
    return response.choices[0].message.content


def format_output(raw_answer: str) -> str:
    """Stage 3: trivial formatting — stands in for a real postprocessing
    step (e.g. markdown cleanup, citation formatting)."""
    return raw_answer.strip().rstrip(".") + "."


def run_pipeline(raw_text: str) -> str:
    # TODO: open the ROOT span first: `with tracer.span("pipeline_run", raw_text=raw_text) as root_span:`
    # Everything below — all three stage calls — needs to happen INSIDE this
    # `with` block for them to nest under it.

    # TODO inside the root span: open a CHILD span for stage 1:
    #   with tracer.span("clean_input", raw_text=raw_text) as span:
    #       cleaned = clean_input(raw_text)
    #       span.set_attribute("output_cleaned_text", cleaned)

    # TODO: open a CHILD span for stage 2:
    #   with tracer.span("call_llm", cleaned_text=cleaned) as span:
    #       raw_answer = call_llm(cleaned)
    #       span.set_attribute("output_raw_answer", raw_answer)
    #       span.set_attribute("model", _MODEL)   # <- no "output_" prefix: goes to metadata, not output

    # TODO: open a CHILD span for stage 3:
    #   with tracer.span("format_output", raw_answer=raw_answer) as span:
    #       final = format_output(raw_answer)
    #       span.set_attribute("output_final", final)

    # TODO: before the root span closes, record the overall result on it too:
    #   root_span.set_attribute("output_final", final)
    #   return final

    raise NotImplementedError("fill in the TODOs above")


if __name__ == "__main__":
    result = run_pipeline("  what is the tallest mountain on Earth?  ")
    print(f"Final output: {result}")

    tracer.flush()
    print("\nCheck the dashboard: one 'pipeline_run' trace with 3 nested child spans.")


# --- Reflection ---------------------------------------------------------
# 1. In the trace tree, "call_llm" is nested under "pipeline_run" and
#    "model" is on that same child span, not the root. If you needed to
#    know exactly which model answered a bad response, would you rather
#    have that fact live on the specific stage's span, or duplicated onto
#    every span in the trace? Why?
# 2. `model` was set WITHOUT the "output_" prefix, landing in metadata
#    instead of output. What would break (or just look wrong in the
#    dashboard) if you'd accidentally named it "output_model" instead?
# 3. This pipeline has exactly one stage that can genuinely fail in an
#    interesting way (the LLM call — rate limits, timeouts, bad output).
#    If clean_input() or format_output() also had real failure modes,
#    would nested spans alone tell you WHICH stage failed, or would you
#    still need something else (e.g. exception handling) on top?
