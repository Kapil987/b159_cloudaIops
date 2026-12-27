from langgraph.graph import StateGraph, END

from app.agents.state import AgentState
from app.agents.nodes.planner import planner_node
from app.agents.nodes.retriever import retriever_node
from app.agents.nodes.responder import responder_node
from app.agents.nodes.general_chat import general_chat_node

workflow = StateGraph(AgentState)

workflow.add_node("planner", planner_node)
workflow.add_node("retriever", retriever_node)
workflow.add_node("responder", responder_node)
workflow.add_node("general_chat", general_chat_node)


def route_intent(state: AgentState) -> str:
    return "retriever" if state["intent"] == "document" else "general_chat"


workflow.set_entry_point("planner")

workflow.add_conditional_edges(
    "planner",
    route_intent,
    {"retriever": "retriever", "general_chat": "general_chat"},
)

workflow.add_edge("retriever", "responder")
workflow.add_edge("responder", END)
workflow.add_edge("general_chat", END)

rag_agent = workflow.compile()
