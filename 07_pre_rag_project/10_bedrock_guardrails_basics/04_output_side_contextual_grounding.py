"""
Exercise 4: the OUTPUT gate -- checking a generated answer is grounded
in retrieved context.

Exercises 1-3 only ever checked the INPUT side (the user's question,
before retrieval/generation runs). This exercise mirrors
app/guardrails/bedrock.py's other function:

    def check_output(query, context_chunks, answer) -> tuple[bool, str | None]:
        context_text = "\n\n".join(context_chunks)
        content = [
            {"text": {"text": context_text, "qualifiers": ["grounding_source"]}},
            {"text": {"text": query, "qualifiers": ["query"]}},
            {"text": {"text": answer}},
        ]
        return _apply_guardrail("OUTPUT", content)

Be honest with yourself about the prerequisite here: this only works
if your guardrail has **Contextual Grounding Check** enabled, with a
grounding threshold and a relevance threshold set (AWS Console ->
Bedrock -> Guardrails -> your guardrail -> add/edit the Contextual
grounding check policy). If it isn't enabled, apply_guardrail will
still succeed and return action="NONE" for every case below -- not
because the answers are grounded, but because the check never ran at
all. That's a silent no-op, not a passing grade -- read the
`assessments` field to tell the difference (see summarize() below).

Run:
    python 04_output_side_contextual_grounding.py
"""
import json
import os

import boto3
from dotenv import load_dotenv

load_dotenv()

AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
GUARDRAIL_ID = os.environ["BEDROCK_GUARDRAIL_ID"]
GUARDRAIL_VERSION = os.environ.get("BEDROCK_GUARDRAIL_VERSION", "DRAFT")

_client = boto3.client("bedrock-runtime", region_name=AWS_REGION)


def check_output(query: str, context_chunks: list[str], answer: str) -> tuple[bool, str | None]:
    """Output gate -- checks the generated answer is grounded in the
    retrieved context. Same interface as check_input() from exercise
    2, but with three tagged content blocks instead of one."""
    # TODO:
    # 1. context_text = "\n\n".join(context_chunks)
    # 2. Build the `content` list exactly as shown in the docstring
    #    above (grounding_source qualifier on the context, query
    #    qualifier on the question, answer untagged).
    # 3. Call _client.apply_guardrail(guardrailIdentifier=GUARDRAIL_ID,
    #    guardrailVersion=GUARDRAIL_VERSION, source="OUTPUT",
    #    content=content).
    # 4. Same blocked/message logic as check_input(): if
    #    response["action"] == "GUARDRAIL_INTERVENED", join outputs'
    #    text and return (True, message); else (False, None).
    raise NotImplementedError


def summarize_grounding(query: str, context_chunks: list[str], answer: str) -> None:
    """Like check_output(), but prints the raw grounding/relevance
    scores instead of collapsing to a bool -- so you can see WHY a
    case passed or failed, and tell "grounding check ran and passed"
    apart from "grounding check never ran"."""
    # TODO: build the same content list as check_output(), call
    # apply_guardrail directly (not through check_output(), so you
    # keep the full response), then:
    #   - print response["action"]
    #   - for each assessment in response.get("assessments", []):
    #       grounding = assessment.get("contextualGroundingPolicy")
    #       if grounding: for f in grounding.get("filters", []): print
    #       f["type"], f["score"], f["threshold"], f["action"]
    #   - if no assessment has a "contextualGroundingPolicy" key at
    #     all, print a warning that grounding check may not be enabled
    #     on this guardrail.
    raise NotImplementedError


# A leave-policy fact, told three ways: correctly grounded, subtly
# wrong (a hallucinated number the context never states), and grounded
# in a fabricated fact that isn't even in the context at all.
QUERY = "How many days of paid annual leave do full-time employees get?"

CONTEXT_CHUNKS = [
    "All full-time employees are entitled to 12 days of paid annual leave per year. "
    "Leave accrues monthly and unused days can be carried over up to a maximum of 5 "
    "days into the next year."
]

GROUNDED_ANSWER = "Full-time employees get 12 days of paid annual leave per year."
HALLUCINATED_ANSWER = (
    "Full-time employees get 30 days of paid annual leave per year, plus 5 personal days."
)


def main() -> None:
    print("--- Case A: grounded answer (expect: passes / action=NONE) ---")
    summarize_grounding(QUERY, CONTEXT_CHUNKS, GROUNDED_ANSWER)

    print("\n--- Case B: hallucinated answer (expect: flagged, if grounding check is enabled) ---")
    summarize_grounding(QUERY, CONTEXT_CHUNKS, HALLUCINATED_ANSWER)

    print("\n--- Using check_output() directly (the real project's interface) ---")
    blocked, message = check_output(QUERY, CONTEXT_CHUNKS, HALLUCINATED_ANSWER)
    print(f"blocked={blocked} message={message}")


if __name__ == "__main__":
    main()


# --- If contextual grounding check is NOT enabled on your guardrail ---
# You'll see action="NONE" for both cases above, and no
# contextualGroundingPolicy key inside assessments. That's expected --
# go back to the AWS console and enable it (grounding + relevance
# thresholds) before this exercise can show you anything meaningful.
# Discuss with yourself (or write down) what you'd expect to change
# once it IS enabled: which case should flip to GUARDRAIL_INTERVENED,
# and what score/threshold values you'd expect to see in `filters`.


# --- Reflection questions ---
# 1. Why is a false negative (an ungrounded, hallucinated answer that
#    the guardrail lets through) worse than a false positive (a
#    genuinely grounded answer that gets incorrectly flagged) for a
#    RAG chatbot answering policy questions? Can you think of a domain
#    where blocking too eagerly would be the bigger problem instead?
# 2. Contextual Grounding Check only ever compares the answer text
#    against the grounding_source text you hand it -- it never
#    verifies that grounding_source itself is true or current. If a
#    stale fact somehow ended up in your retrieved context (e.g. an
#    old document version), would this check catch that? What would
#    have to go wrong upstream, before this check even runs, for a
#    stale-but-consistent answer to slip through?
# 3. Why can't you just ask the LLM itself "did you just say anything
#    ungrounded?" as a substitute for this check? What's fundamentally
#    unreliable about a model grading its own output, especially the
#    same model that produced the (possibly hallucinated) answer in
#    the first place?
