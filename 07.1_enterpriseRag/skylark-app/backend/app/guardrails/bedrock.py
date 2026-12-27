import boto3
from app.config import settings

_client = boto3.client("bedrock-runtime", region_name=settings.AWS_REGION)


def _apply_guardrail(source: str, content: list[dict]) -> tuple[bool, str | None]:
    """Call Bedrock's apply_guardrail. Returns (blocked, message_to_show_user)."""
    response = _client.apply_guardrail(
        guardrailIdentifier=settings.BEDROCK_GUARDRAIL_ID,
        guardrailVersion=settings.BEDROCK_GUARDRAIL_VERSION,
        source=source,
        content=content,
    )

    if response["action"] == "GUARDRAIL_INTERVENED":
        blocked_text = " ".join(
            output["text"] for output in response.get("outputs", []) if "text" in output
        )
        return True, blocked_text or "This request was blocked by a content safety guardrail."

    return False, None


def check_input(query: str) -> tuple[bool, str | None]:
    """Input gate — screens the incoming query before retrieval runs."""
    return _apply_guardrail("INPUT", [{"text": {"text": query}}])


def check_output(query: str, context_chunks: list[str], answer: str) -> tuple[bool, str | None]:
    """Output gate — checks the generated answer is grounded in the retrieved context."""
    context_text = "\n\n".join(context_chunks)
    content = [
        {"text": {"text": context_text, "qualifiers": ["grounding_source"]}},
        {"text": {"text": query, "qualifiers": ["query"]}},
        {"text": {"text": answer}},
    ]
    return _apply_guardrail("OUTPUT", content)
