"""Check the question on the way in and the answer on the way out, with Bedrock Guardrails."""
import os

from langsmith import traceable

from app.models import bedrock


def blocked(source: str, content: list[dict]) -> bool:
    guardrail_id = os.getenv("BEDROCK_GUARDRAIL_ID")
    if not guardrail_id:
        raise RuntimeError("BEDROCK_GUARDRAIL_ID is empty in .env. Create the guardrail first (setup guide, part 6).")
    response = bedrock.apply_guardrail(
        guardrailIdentifier=guardrail_id,
        guardrailVersion=os.getenv("BEDROCK_GUARDRAIL_VERSION", "DRAFT"),
        source=source,
        content=content,
    )
    return response["action"] == "GUARDRAIL_INTERVENED"


@traceable
def bad_question(question: str) -> bool:
    return blocked("INPUT", [{"text": {"text": question}}])


@traceable
def bad_answer(question: str, answer: str, found: list[dict]) -> bool:
    if answer.startswith("I don't know"):
        return False  # nothing to check against the documents
    documents = "\n\n".join(c["text"] for c in found)
    return blocked("OUTPUT", [
        {"text": {"text": documents, "qualifiers": ["grounding_source"]}},
        {"text": {"text": question, "qualifiers": ["query"]}},
        {"text": {"text": answer}},
    ])
