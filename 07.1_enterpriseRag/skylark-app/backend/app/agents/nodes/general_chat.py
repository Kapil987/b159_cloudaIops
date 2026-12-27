from app.observability import tracer
from app.agents.state import AgentState
from app.generation.llm import general_chat


def general_chat_node(state: AgentState) -> dict:
    with tracer.span("agent_general_chat", input_query=state["query"]) as span:
        answer = general_chat(state["query"], memory_context=state["memory_context"])
        span.set_attribute("output_answer", answer)

    return {"answer": answer, "context_chunks": [], "retrieved_results": []}
