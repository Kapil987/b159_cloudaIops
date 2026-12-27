from app.observability import tracer
from app.agents.state import AgentState
from app.generation.llm import generate_answer


def responder_node(state: AgentState) -> dict:
    with tracer.span(
        "agent_responder",
        input_query=state["query"],
        input_context_chunks=state["context_chunks"],
    ) as span:
        answer = generate_answer(
            state["query"], state["context_chunks"], principals=state["principals"]
        )
        span.set_attribute("output_answer", answer)

    return {"answer": answer}
