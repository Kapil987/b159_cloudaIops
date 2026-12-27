"""Write the answer: from our documents, or as normal chat."""
from langsmith import traceable

from app.models import chat

RULES = (
    "Answer the question using only the context. "
    "Use one or two full sentences that make sense without reading the question. "
    "If the context has a rule that forbids what the user wants, say no and give the rule. "
    "If the context has nothing about the topic, never say yes or no. Reply with only this: "
    "I don't know. Our documents don't cover this."
)
CHAT_RULES = (
    "You are the assistant of the airline Skylark Air. Reply in one or two friendly sentences. "
    "If the user asks about something in the earlier messages, such as their name, give that answer directly. "
    "Never state an airline rule, price or promise here."
)


@traceable
def answer_from(question: str, found: list[dict]) -> str:
    context = "\n\n---\n\n".join(c["text"] for c in found)
    return chat(RULES, f"Context:\n{context}\n\nQuestion: {question}")


@traceable
def small_talk(question: str, history: str) -> str:
    return chat(CHAT_RULES, f"Earlier messages:\n{history or 'none'}\n\nReply to this new message: {question}")
