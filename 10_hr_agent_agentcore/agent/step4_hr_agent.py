"""STEP 4: the agent, built with LangGraph. It contacts ONE candidate using tools.

    START -> agent -> tools -> agent -> ... -> END

The LLM decides which tool to call and writes the friendly words.
Our code owns the facts: who gets the email, the time, and the Zoom link.
"""
from datetime import datetime
from threading import Lock

from langchain_core.tools import tool
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

import step3_zoom_and_email as services
from settings import get_model

SYSTEM_PROMPT = """You are a polite HR assistant. You contact one candidate.

If the decision is "selected": first call create_meeting, then call send_message.
If the decision is "rejected": only call send_message.

IMPORTANT: "selected" means invited to an INTERVIEW. It is not a job offer. Never say or suggest
that the candidate got the job, was hired, or will join the team.

Write a short, warm message (3 to 5 sentences) in plain text.
Start directly with the first sentence. Do not write "Hi", the name, a sign-off, a date, a time or a link.
The system adds them to this same email, so never say that details will come later.
For a rejection, be kind and do not promise anything.
Call send_message exactly once. Then reply with the word: done"""


def build_graph(tools: list):
    model = get_model(temperature=0.3).bind_tools(tools)

    def agent(state: MessagesState) -> dict:
        return {"messages": [model.invoke([("system", SYSTEM_PROMPT), *state["messages"]])]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", agent)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition)  # wants a tool? go to tools. If not, END
    graph.add_edge("tools", "agent")
    return graph.compile()


def contact_candidate(job_title: str, candidate: dict, start: datetime | None):
    """candidate needs: name, email, matched, decision. start is None for a rejection.

    Yields a text for every step, so the web page can show it live. The last item is the result (a dict).
    """
    selected = candidate["decision"] == "selected"
    log = {"name": candidate["name"], "decision": candidate["decision"]}  # what really happened
    one_at_a_time = Lock()  # LangGraph can run two tools together, and we never want two emails

    @tool
    def create_meeting() -> str:
        """Create the Zoom interview for this candidate. Call this before send_message."""
        with one_at_a_time:
            if "zoom" not in log:
                log["zoom"] = services.create_zoom_meeting(f"Interview: {candidate['name']}", start)
        return f"Zoom meeting: {log['zoom']['status']}"

    @tool
    def send_message(message: str) -> str:
        """Send the email to this candidate.

        Args:
            message: The body of the email, without greeting, sign-off, date or link.
        """
        with one_at_a_time:
            if "email" in log:
                return "Already sent. Do not send again."
            if selected and "zoom" not in log:
                return "Error: call create_meeting first."

            body = f"Hello {candidate['name']},\n\n{message}\n\n"
            if selected:
                body += f"Interview: {start:%A, %d %B %Y at %H:%M} IST\nZoom link: {log['zoom']['join_url']}\n\n"
            body += "Best regards,\nHR Team"

            subject = f"Interview invitation: {job_title}" if selected else f"Your application: {job_title}"
            log["email"] = services.send_email(candidate["email"], subject, body)
            log["body"] = body
        return f"Email: {log['email']['status']}"

    # A rejected candidate's agent does not even HAVE the Zoom tool.
    graph = build_graph([create_meeting, send_message] if selected else [send_message])
    task = (
        f"Job: {job_title}\n"
        f"Candidate: {candidate['name']}\n"
        f"Matching skills: {', '.join(candidate['matched']) or 'none'}\n"
        f"Decision: {candidate['decision']}"
    )

    try:
        # stream() is like invoke(), but it tells us every time a node finishes.
        for update in graph.stream(
            {"messages": [("user", task)]},
            # run_name is the title in LangSmith. recursion_limit stops an endless loop.
            {"run_name": f"contact {candidate['name']}", "recursion_limit": 12},
            stream_mode="updates",
        ):
            if "agent" in update:
                for call in update["agent"]["messages"][-1].tool_calls:
                    yield f"{candidate['name']}: agent calls {call['name']}"
            if "tools" in update:
                for message in update["tools"]["messages"]:
                    yield f"{candidate['name']}: {message.content}"
    except Exception as error:
        log["error"] = str(error)

    # Do not trust the LLM when it says "done". Check our own log.
    if "email" not in log:
        log.setdefault("error", "The email was not sent.")
    yield log


if __name__ == "__main__":
    person = {"name": "Aarav Kapoor", "email": "aarav@example.com", "matched": ["Python", "Docker"]}
    for item in contact_candidate("MLOps Engineer", {**person, "decision": "selected"}, datetime(2030, 1, 15, 14, 0)):
        print(item)
