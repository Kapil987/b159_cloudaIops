from typing import TypedDict


class AgentState(TypedDict):
    query: str
    principals: list[str]
    memory_context: str
    intent: str  # "document" | "general", set by the planner node
    context_chunks: list[str]
    retrieved_results: list[dict]
    answer: str
