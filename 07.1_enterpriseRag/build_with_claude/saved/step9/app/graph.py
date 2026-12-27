"""The whole path of a question: check, remember, decide, search, answer, check, save."""
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langsmith import traceable

from app import memory
from app.answer import answer_from, small_talk
from app.guardrails import bad_answer, bad_question
from app.models import choose
from app.search import search

PLANNER_RULES = """You are a router. You never answer the message. You only sort it.

Is the message only about the user or this chat? Examples: a greeting, thanks, their name, what they said before.
- yes: reply general
- no: reply document

Everything about flights, tickets, refunds, bags, codes, rules, prices or limits is document.

"Hi there" -> general
"What is my name?" -> general
"DX-471" -> document
"Hello, how much is an extra bag?" -> document

Reply with one word: general or document."""


BLOCKED_QUESTION = "I can't help with that request."
BLOCKED_ANSWER = "I can't give a safe answer to that. Please contact our support team."


class State(TypedDict, total=False):
    question: str
    role: str
    user: str
    history: str
    route: str
    found: list[dict]
    answer: str
    blocked: bool


def check_question_step(state: State) -> dict:
    return {"blocked": True, "answer": BLOCKED_QUESTION} if bad_question(state["question"]) else {"blocked": False}


def recall_step(state: State) -> dict:
    return {"history": memory.recall(state["user"])}


def planner_step(state: State) -> dict:
    return {"route": choose(PLANNER_RULES, state["question"], ["document", "general"])}


def search_step(state: State) -> dict:
    return {"found": search(state["question"], state["role"])}


def answer_step(state: State) -> dict:
    # No memory here on purpose: an old price from the chat must not beat today's document.
    return {"answer": answer_from(state["question"], state["found"])}


def check_answer_step(state: State) -> dict:
    if bad_answer(state["question"], state["answer"], state["found"]):
        return {"blocked": True, "answer": BLOCKED_ANSWER}
    return {"blocked": False}


def chat_step(state: State) -> dict:
    return {"answer": small_talk(state["question"], state["history"])}


def save_step(state: State) -> dict:
    memory.save(state["user"], state["question"], state["answer"])
    return {}


graph = StateGraph(State)
for name, step in {
    "check_question": check_question_step, "recall": recall_step, "planner": planner_step, "search": search_step,
    "write": answer_step, "check_answer": check_answer_step, "chat": chat_step, "save": save_step,
}.items():
    graph.add_node(name, step)
graph.add_edge(START, "check_question")
graph.add_conditional_edges("check_question", lambda s: s["blocked"], {True: END, False: "recall"})
graph.add_edge("recall", "planner")
graph.add_conditional_edges("planner", lambda s: s["route"], {"document": "search", "general": "chat"})
graph.add_edge("search", "write")
graph.add_edge("write", "check_answer")
graph.add_conditional_edges("check_answer", lambda s: s["blocked"], {True: END, False: "save"})
graph.add_edge("chat", "save")
graph.add_edge("save", END)
app = graph.compile()


@traceable
def ask(question: str, role: str, user: str, on_step=lambda name, update: None) -> dict:
    """Runs the graph. on_step is called after every step, so we can show the progress."""
    result = {"found": []}
    for event in app.stream({"question": question, "role": role, "user": user}):
        for name, update in event.items():
            result.update(update or {})
            on_step(name, update or {})
    return result
