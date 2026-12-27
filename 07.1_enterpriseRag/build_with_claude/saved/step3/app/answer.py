"""Search first, then answer only from what we found."""
from langsmith import traceable

from app.models import chat
from app.search import search

RULES = (
    "Answer the question using only the context. "
    "Use one or two full sentences that make sense without reading the question. "
    "If the context has a rule that forbids what the user wants, say no and give the rule. "
    "If the context has nothing about the topic, never say yes or no. Reply with only this: "
    "I don't know. Our documents don't cover this."
)


def answer_from(question: str, found: list[dict]) -> str:
    context = "\n\n---\n\n".join(c["text"] for c in found)
    return chat(RULES, f"Context:\n{context}\n\nQuestion: {question}")


@traceable
def ask(question: str, meaning_only: bool = False) -> dict:
    found = search(question, meaning_only)
    return {"answer": answer_from(question, found), "found": found}
